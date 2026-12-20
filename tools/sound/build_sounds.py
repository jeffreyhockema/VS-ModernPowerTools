"""Builds every sound of the Outdoor Power Equipment mod from real CC0 recordings (see CREDITS-SOUNDS.md).

    python tools/sound/build_sounds.py            # download (cached in the git-ignored src/) and build everything
    python tools/sound/build_sounds.py chainsaw   # only some tools (the common sounds are always rebuilt)

Needs numpy, scipy, soundfile, ffmpeg (libvorbis) and curl. Writes mono 44.1 kHz Ogg Vorbis (q5) to
assets/outdoorpower/sounds/<tool>/ and sounds/common/, a report to src/report.json, and prints the measurements.
"""
# ---- DSP helpers ----
import numpy as np, soundfile as sf, subprocess, pathlib
from scipy import signal
SR = 44100
HERE = pathlib.Path(__file__).parent
WAV = HERE / "src" / "wav"

def load(i, t0=0.0, t1=None):
    x, sr = sf.read(WAV / f"{i}.wav"); assert sr == SR
    return x[int(t0*SR): None if t1 is None else int(t1*SR)].copy()

def rms_db(x): return 20*np.log10(np.sqrt(np.mean(x**2)) + 1e-12)
def peak_db(x): return 20*np.log10(np.max(np.abs(x)) + 1e-12)

def hp(x, fc=35.0, order=4):
    sos = signal.butter(order, fc, 'hp', fs=SR, output='sos')
    return signal.sosfiltfilt(sos, x)

def bandpass(x, lo, hi, order=4):
    return signal.sosfiltfilt(signal.butter(order, [lo, hi], 'bp', fs=SR, output='sos'), x)

def lowpass(x, fc, order=4):
    return signal.sosfiltfilt(signal.butter(order, fc, 'lp', fs=SR, output='sos'), x)

def resample_ratio(x, ratio):
    """Speed up by ratio (>1 = higher pitch, shorter) via polyphase resampling."""
    from fractions import Fraction
    fr = Fraction(ratio).limit_denominator(1000)
    return signal.resample_poly(x, fr.denominator, fr.numerator)

def f0_comb(seg, lo=8, hi=320, nh=12, pick=0.85):
    """Firing-rate estimate: whitened harmonic-sum comb; highest f0 within `pick` of the best score."""
    n = len(seg); N = 1 << int(np.ceil(np.log2(n*4)))
    sp = np.log(np.abs(np.fft.rfft(seg*np.hanning(n), N)) + 1e-9); fq = np.fft.rfftfreq(N, 1/SR)
    k = max(3, int(60/fq[1])); sm = np.convolve(sp, np.ones(k)/k, 'same'); w = np.maximum(sp-sm, 0)
    fr = np.arange(lo, hi, 0.1); sc = np.zeros(len(fr))
    for h in range(1, nh+1):
        sc += w[np.minimum(np.round(fr*h/fq[1]).astype(int), len(w)-1)]/np.sqrt(h)
    cand = np.where(sc >= pick*sc.max())[0]
    # local maxima among candidates -> highest frequency
    pk = [c for c in cand if sc[c] == sc[max(0, c-30):c+31].max()]
    return fr[pk[-1]], sc.max()/sc.mean()

def f0_track(x, win=0.6, hop=0.3, **kw):
    n = int(win*SR); return [(s/SR, *f0_comb(x[s:s+n], **kw)) for s in range(0, len(x)-n+1, int(hop*SR))]

def env_db(x, win=0.1, hop=None):
    n = int(win*SR); hop = hop or n
    return np.array([rms_db(x[s:s+n]) for s in range(0, len(x)-n+1, hop)])

def level_flatten(x, win=0.3, maxdb=8.0):
    """Gentle slow-gain levelling (windows >> firing period) to remove slow pulsing."""
    from scipy.ndimage import uniform_filter1d
    n = int(win*SR)|1
    e = np.sqrt(uniform_filter1d(x**2, n, mode='nearest') + 1e-12)
    g = np.mean(e)/e; g = np.clip(g, 10**(-maxdb/20), 10**(maxdb/20))
    g = uniform_filter1d(g, n, mode='nearest')
    y = x*g
    e2 = np.sqrt(uniform_filter1d(y**2, n, mode='nearest') + 1e-12)
    return y*np.clip(np.mean(e2)/e2, 0.5, 2.0)

def xfade_weights(m, rho):
    t = (np.arange(m)+0.5)/m
    a, b = t, 1-t               # a: incoming, b: outgoing
    norm = np.sqrt(a**2 + b**2 + 2*rho*a*b)
    return a/norm, b/norm

def make_loop(x, length, fade, lag_search=None):
    """x: source longer than length+fade. Phase is matched on the tonal (<700 Hz) part; the tail is cross-faded
    into the head with coherent (linear) weights on the low band and equal-power weights on the noisy high band."""
    F = int(fade*SR); L0 = int(length*SR)
    lo = lowpass(x, 700, 2); hi = x - lo
    smin = L0 - int(0.25*SR) if lag_search is None else L0 - int(lag_search*SR)
    smax = L0 + int(0.25*SR) if lag_search is None else L0 + int(lag_search*SR)
    smin = max(smin, 2*F); smax = min(smax, len(x)-F)
    head = lo[:F]; seg = lo[smin:smax+F]
    c = signal.correlate(seg, head, mode='valid', method='fft')
    e = np.sqrt(np.convolve(seg**2, np.ones(F), 'valid') * np.sum(head**2)) + 1e-12
    r = c/e; L = smin + int(np.argmax(r)); rho_lo = float(np.clip(r.max(), 0, 1))
    h2, t2 = hi[:F], hi[L:L+F]
    rho_hi = float(np.clip(np.dot(h2, t2)/(np.linalg.norm(h2)*np.linalg.norm(t2)+1e-12), 0, 1))
    al, bl = xfade_weights(F, rho_lo); ah, bh = xfade_weights(F, rho_hi)
    mix = lo[:F]*al + lo[L:L+F]*bl + hi[:F]*ah + hi[L:L+F]*bh
    loop = np.concatenate([mix, x[F:L]])
    return loop, dict(L=L, rho=rho_lo, rho_hi=rho_hi)

def soft_limit(x, ceil_db=-1.0, knee=0.6):
    c = 10**(ceil_db/20); t = knee*c
    y = np.where(np.abs(x) > t, np.sign(x)*(t + (c-t)*np.tanh((np.abs(x)-t)/(c-t))), x)
    return y

def to_rms(x, target_db, ceil_db=-1.0):
    x = x*10**((target_db-rms_db(x))/20)
    return soft_limit(x, ceil_db)

def fade(x, fi=0.0, fo=0.0):
    x = x.copy()
    if fi: n = int(fi*SR); x[:n] *= np.sin(np.linspace(0, np.pi/2, n))**2
    if fo: n = int(fo*SR); x[-n:] *= np.cos(np.linspace(0, np.pi/2, n))**2
    return x

def band_levels(x, nb=28, lo=40, hi=12000):
    f = np.geomspace(lo, hi, nb+1); N = len(x)
    sp = np.abs(np.fft.rfft(x*np.hanning(N)))**2; fq = np.fft.rfftfreq(N, 1/SR)
    return np.array([10*np.log10(sp[(fq>=f[i])&(fq<f[i+1])].sum()+1e-12) for i in range(nb)])

def seam_check(loop, win=0.06):
    """Tile twice; compare spectrum/level at the seam with windows elsewhere in the loop."""
    L = len(loop); t = np.concatenate([loop, loop, loop]); n = int(win*SR); hop = n//2
    seam = L
    def wspec(c): return band_levels(t[c-n//2:c+n//2], nb=24, lo=60, hi=10000)
    def wlev(c): return rms_db(t[c-n//2:c+n//2])
    ref_c = [c for c in range(L+n, 2*L-n, hop) if abs(c-seam) > 3*n and abs(c-(seam+L)) > 3*n]
    refs = np.array([wspec(c) for c in ref_c]); lev = np.array([wlev(c) for c in ref_c])
    ss = wspec(seam); sl = wlev(seam)
    mean_ref = refs.mean(0)
    d_seam = float(np.sqrt(np.mean((ss-mean_ref)**2)))
    d_ref = np.array([np.sqrt(np.mean((r-mean_ref)**2)) for r in refs])
    # also jump in waveform
    d1 = np.abs(np.diff(t)); jump = float(d1[seam-1]/ (np.sqrt(np.mean(d1[seam-2000:seam-10]**2))+1e-12))
    return dict(seam_spec_dist=d_seam, ref_dist_med=float(np.median(d_ref)), ref_dist_p95=float(np.percentile(d_ref,95)),
                seam_lvl_dev=float(sl-np.mean(lev)), lvl_dev_ref_max=float(np.max(np.abs(lev-np.mean(lev)))), jump=jump)

def encode_ogg(x, path, q=5):
    """Encode mono Vorbis; Vorbis can overshoot, so re-limit until the *decoded* peak is <= -1 dBFS."""
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    y = x
    for _ in range(5):
        pcm = (np.clip(y, -1, 1)*32767).astype('<i2').tobytes()
        subprocess.run(["ffmpeg","-v","error","-y","-f","s16le","-ar",str(SR),"-ac","1","-i","-","-c:a","libvorbis","-q:a",str(q),str(path)],
                       input=pcm, check=True)
        over = peak_db(decode_ogg(path)) + 1.0
        if over <= 0: break
        y = soft_limit(y, ceil_db=peak_db(y) - over - 0.3, knee=0.5)

def decode_ogg(path):
    """Decode like a game's Vorbis reader would (libsndfile honours the exact granule length)."""
    x, sr = sf.read(str(path)); assert sr == SR
    return x if x.ndim == 1 else x.mean(1)


def fire_rate(x, lo, hi, allow_double=True):
    """Firing rate: best harmonic comb; if the comb landed on a weak half-order line (odd harmonics much weaker
    than even ones) report double that."""
    f, _ = f0_comb(x, lo, hi, pick=1.0)
    if not allow_double: return f
    N = 1 << int(np.ceil(np.log2(len(x)*4))); sp = np.abs(np.fft.rfft(x*np.hanning(len(x)), N)); fq = np.fft.rfftfreq(N, 1/SR)
    def mag(h): 
        m = (fq > h*0.985) & (fq < h*1.015); return sp[m].max() if m.any() else 0
    odd = np.mean([mag(f*k) for k in (1, 3, 5)]); even = np.mean([mag(f*k) for k in (2, 4, 6)])
    return 2*f if odd < 0.35*even and 2*f <= hi*1.1 else f


def events(x,thr=14,gap=0.12,minlen=0.15,hop=0.01):
    e=env_db(x,0.02,int(hop*SR)); fl=np.percentile(e,10); mx=e.max()
    act=e>max(fl+thr, mx-35); out=[]; s=None
    for k,a in enumerate(act):
        if a and s is None: s=k
        if not a and s is not None: out.append([s*hop,k*hop]); s=None
    if s is not None: out.append([s*hop,len(act)*hop])
    m=[]
    for o in out:
        if m and o[0]-m[-1][1]<gap: m[-1][1]=o[1]
        else: m.append(o)
    return [(round(a,2),round(b,2),round(float(np.max(e[int(a/hop):int(b/hop)+1])),1)) for a,b in m if b-a>=minlen]

import sys, json, concurrent.futures as cf

import re, subprocess, json, urllib.request
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
# (freesound user, sound id): every source is CC0 - the sound page is re-checked on download and anything else is refused.
SOURCES = [
    ("fkurz", 169127), ("lonemonk", 185579), ("gthall", 222809), ("ivolipa", 345992), ("ivolipa", 345995), ("BeeProductive", 384925), ("Jedo", 396463), ("straget", 404340), ("straget", 408203), ("forfie", 413550), ("cgoulao", 426416), ("KieranKeegan", 431478), ("Stefan021", 431741), ("caquet", 432222), ("kyles", 453259), ("AugustSandberg", 508846), ("gecop", 522118), ("TheSupremeMuffinPooter", 525268), ("guyburns", 558414), ("Pagey1969", 566048), ("prpl.jlyfsh", 625642), ("prpl.jlyfsh", 625643), ("hardwareshaba", 651715), ("LiezelDippenaar", 707540), ("Groovy_Studio", 717429), ("Mihacappy", 861293)]

def _get(url):  # curl uses the OS certificate store (python's bundled one rejects freesound's chain on some machines)
    return subprocess.run(["curl", "-sSL", "--fail", "-A", UA, url], capture_output=True, check=True, timeout=180).stdout

def download_sources():
    src = HERE / "src"; (src/"wav").mkdir(parents=True, exist_ok=True)
    for user, sid in SOURCES:
        wav = src/"wav"/f"{sid}.wav"
        if wav.exists(): continue
        html = _get(f"https://freesound.org/people/{user}/sounds/{sid}/").decode("utf8", "replace")
        if not re.search(r'href="https?://creativecommons\.org/publicdomain/zero/1\.0/', html):
            raise SystemExit(f"{sid}: licence is not CC0 - refusing to use it")
        m = re.search(r'https://cdn\.freesound\.org/previews/[^"\']+?%d_[^"\']+?-hq\.mp3' % sid, html)
        (src/f"{sid}.mp3").write_bytes(_get(m.group(0)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src/f"{sid}.mp3"), "-ac", "1", "-ar", str(SR), str(wav)], check=True)

# ---- Recipes: which real recording becomes which game sound ----
import numpy as np

OUT = HERE.parent.parent / "assets" / "outdoorpower" / "sounds"
IDLE_DB, REV_DB, CUT_DB = -18.0, -14.0, -14.0

# loops: (src, t0, t1, resample ratio, loop length s, extras)
LOOPS = {
 "chainsaw": {
  "idle": dict(src=185579, t0=38.0, t1=43.4, ratio=0.95, L=2.8, flatten=True),
  "rev":  dict(src=508846, t0=47.1, t1=51.0, ratio=0.89, L=3.0, flatten=True),
  "cut":  dict(src=431741, t0=20.0, t1=27.0, ratio=1.04, L=3.2, flatten=True),
 },
 "polesaw": {
  "idle": dict(src=396463, t0=10.5, t1=15.8, ratio=0.93, L=3.0, flatten=True),
  "rev":  dict(src=345995, t0=6.4, t1=10.8, ratio=0.965, L=3.0, flatten=True),
  "cut":  dict(src=345992, t0=14.5, t1=19.0, ratio=0.88, L=3.0, flatten=True),
 },
 "trimmer": {
  "idle": dict(src=508846, t0=34.4, t1=37.4, ratio=0.92, L=2.3, flatten=True),
  "rev":  dict(src=861293, t0=8.5, t1=12.6, ratio=1.0, L=3.0, flatten=True),
  "cut":  dict(src=384925, t0=14.0, t1=18.8, ratio=1.0, L=3.0, flatten=True),
 },
 "brushcutter": {
  "idle": dict(src=625643, t0=8.0, t1=12.3, ratio=0.85, L=2.8, flatten=True),
  "rev":  dict(src=404340, t0=10.8, t1=14.8, ratio=0.91, L=3.0, flatten=True),
  "cut":  dict(src=404340, t0=28.2, t1=32.6, ratio=1.0, L=3.0, flatten=True,
               mix=dict(src=426416, t0=17.4, t1=22.4, hp=1200, gain_db=-6.0)),
 },
 "mower": {
  "idle": dict(src=566048, t0=30.0, t1=44.0, ratio=1.0, L=3.0, psola=14.0, flatten=True),
  "rev":  dict(src=431478, t0=4.9, t1=9.2, ratio=0.98, L=3.0, flatten=True),
  "cut":  dict(src=408203, t0=30.0, t1=34.2, ratio=1.0, L=3.0, flatten=True),
 },
}
# one-shots: list of pieces [(src,t0,t1)] joined with short crossfades; ratio resamples the whole thing
PULLS = {
 "chainsaw":    [dict(pieces=[(625642, 3.80, 4.50)]), dict(pieces=[(625642, 6.88, 7.50)])],
 "polesaw":     [dict(pieces=[(625642, 4.56, 5.40)], ratio=0.92), dict(pieces=[(625642, 6.11, 6.72)], ratio=0.92)],
 "trimmer":     [dict(pieces=[(625643, 2.92, 3.80)], ratio=1.1), dict(pieces=[(625643, 5.48, 6.20)], ratio=1.1)],
 "brushcutter": [dict(pieces=[(426416, 0.30, 1.13)]), dict(pieces=[(426416, 3.36, 4.25)])],
 "mower":       [dict(pieces=[(566048, 7.12, 8.00)]), dict(pieces=[(222809, 12.00, 12.80)])],
}
STARTS = {
 "chainsaw":    dict(pieces=[(453259, 0.55, 0.95), (453259, 1.95, 4.0)], ratio=0.87),
 "polesaw":     dict(pieces=[(396463, 5.2, 7.7)], ratio=0.93),
 "trimmer":     dict(pieces=[(651715, 0.04, 0.75), (508846, 34.0, 35.5)], ratio=1.0),
 "brushcutter": dict(pieces=[(625643, 5.45, 7.95)], ratio=0.85),
 "mower":       dict(pieces=[(566048, 7.2, 7.75), (431478, 1.7, 3.9)], ratio=1.0),
}
STOPS = {
 "chainsaw":    dict(pieces=[(413550, 6.7, 8.2)]),
 "polesaw":     dict(pieces=[(169127, 17.3, 18.8)], ratio=1.05),
 "trimmer":     dict(pieces=[(707540, 3.95, 5.3)], ratio=0.9),
 "brushcutter": dict(pieces=[(625643, 16.3, 17.7)]),
 "mower":       dict(pieces=[(431478, 9.4, 10.8)]),
}

# ---- Build ----

def psola_slow(x, f_src, f_out):
    """Period-synchronous grain re-spacing: same timbre, lower firing rate."""
    T = SR/f_src; lp = lowpass(x, 180)
    marks = [int(np.argmax(lp[:int(1.5*T)]))+int(T)]
    while True:
        a = marks[-1] + int(0.8*T); b = marks[-1] + int(1.2*T)
        if b + int(1.5*T) >= len(x): break
        marks.append(a + int(np.argmax(lp[a:b])))
    Tout = SR/f_out; G = int(2.6*T)|1; w = np.hanning(G)
    n = int(len(marks)*Tout) + 2*G; y = np.zeros(n); ws = np.zeros(n)
    for k, m in enumerate(marks):
        if m-G//2 < 0 or m+G//2+1 > len(x): continue
        c = int(G + k*Tout); y[c-G//2:c+G//2+1] += x[m-G//2:m+G//2+1]*w; ws[c-G//2:c+G//2+1] += w
    ok = ws > 0.5*ws.max(); y[ok] /= ws[ok]
    idx = np.where(ok)[0]; return y[idx[0]+G//2: idx[-1]-G//2]

def prep(spec):
    x = load(spec["src"], spec["t0"], spec["t1"])
    if "mix" in spec:
        m = spec["mix"]; y = load(m["src"], m["t0"], m["t1"])[:len(x)]
        y = np.pad(y, (0, len(x)-len(y)), mode='wrap'); y = signal.sosfiltfilt(signal.butter(4, m["hp"], 'hp', fs=SR, output='sos'), y)
        x = x/np.sqrt(np.mean(x**2)) + y/np.sqrt(np.mean(y**2))*10**(m["gain_db"]/20)
    if spec.get("ratio", 1) != 1: x = resample_ratio(x, spec["ratio"])
    x = hp(x)
    if "psola" in spec: x = psola_slow(x, f0_comb(x[:int(2*SR)], 15, 40)[0], spec["psola"])
    if spec.get("flatten"): x = level_flatten(x)
    return x

def build_loop(spec, tgt):
    x = prep(spec); F = spec.get('fade', 0.15)
    L = spec["L"]; avail = len(x)/SR - F
    if avail < L: L = avail - 0.05
    lag = min(0.25, max(0.02, (avail - L)))
    loop, info = make_loop(x, L, F, lag_search=lag)
    loop = loop - np.mean(loop)
    return to_rms(loop, tgt), info

def stats(loop, lo, hi):
    f0 = fire_rate(loop, lo, hi, allow_double=(lo > 20)); f0h = f0_comb(loop, lo, hi)[0]
    e = env_db(np.tile(loop, 2), 0.25, int(0.125*SR)); e = e[:int(len(loop)/(0.125*SR))]
    return dict(dur=len(loop)/SR, f0=float(f0), f0hi=float(f0h), rms=float(rms_db(loop)), peak=float(peak_db(loop)), rms_range=float(e.max()-e.min()))

def join(pieces, ratio=1.0, xf=0.015):
    parts = []
    for p in pieces: parts.append(load(*p))
    return parts

def oneshot(spec, kind, ref_idle=IDLE_DB):
    parts = [hp(load(*p)) for p in spec["pieces"]]
    if kind == "start":
        for k, p in enumerate(parts):
            parts[k] = p*10**((ref_idle - rms_db(p[-int(.3*SR):]))/20) if k == len(parts)-1 else p*10**((-20 - rms_db(p))/20)
        if len(parts) == 2 and spec["pieces"][0][0] == spec["pieces"][1][0]:  # same recording: keep a short natural gap
            pass
    else:
        parts = [p for p in parts]
    n = int(0.015*SR); y = parts[0]
    for p in parts[1:]:
        a = np.sin(np.linspace(0, np.pi/2, n)); y = np.concatenate([y[:-n], y[-n:]*a[::-1]*1 + p[:n]*a, p[n:]])
    if spec.get("ratio", 1) != 1: y = resample_ratio(y, spec["ratio"])
    return y

def do_pull(t, k, spec):
    y = oneshot(spec, "pull"); y = fade(y, 0.004, 0.06)
    if len(y) > 0.9*SR: y = fade(y[:int(0.9*SR)], 0, 0.1)
    y = y*10**((-3-peak_db(y))/20); return soft_limit(y)

def do_start(t, spec):
    y = oneshot(spec, "start"); y = fade(y, 0.004, 0.02)
    p = peak_db(y)
    if p > 3: y = y*10**((3-p)/20)
    return soft_limit(y)

def do_stop(t, spec):
    y = oneshot(spec, "stop"); y = fade(y, 0.004, 0.12)
    y = y*10**((-16 - rms_db(y[:int(.25*SR)]))/20); p = peak_db(y)
    if p > -1: y = y*10**((-1.5-p)/20)
    return y

def verify(path, orig, loop=True):
    d = decode_ogg(path); r = dict(dec_len=len(d), orig_len=len(orig), dec_rms=float(rms_db(d)), dec_peak=float(peak_db(d)))
    if loop:
        n = min(len(d), len(orig)); r["wave_err_db"] = float(rms_db(d[:n]-orig[:n]) - rms_db(orig[:n]))
        r["seam_dec"] = seam_check(d); r["seam_orig"] = seam_check(orig)
    return r

def window_pick(x, L, hop=0.25):
    e = env_db(x, 0.05, int(0.05*SR)); n = int(L/0.05); best = None
    for s in range(0, len(e)-n, int(hop/0.05)):
        sc = e[s:s+n].mean() - 0.7*e[s:s+n].std()
        if best is None or sc > best[0]: best = (sc, s*0.05)
    return best[1]

def common():
    rep = {}; out = OUT/"common"
    x = load(522118); t = window_pick(x[int(8*SR):int(165*SR)], 2.0) + 8
    y = fade(hp(x[int(t*SR):int((t+2.0)*SR)]), 0.12, 0.2); y = to_rms(y, -18); encode_ogg(y, out/"refuel.ogg")
    rep["common/refuel"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), src=f"522118 {t:.2f}-{t+2:.2f}")
    # service: a run of ratchet clicks from the densest part of the recording; long silent gaps are shortened
    x = hp(load(717429)); ev = [a for a, b2, m in events(x, thr=14, gap=0.04, minlen=0.01) if a > 23]
    t = max(ev, key=lambda a: sum(1 for e in ev if a <= e < a+2.6)); t = max(0, t-0.03); seg = x[int(t*SR):int((t+2.6)*SR)]
    e = env_db(seg, 0.01, int(0.01*SR)); quiet = e < e.max()-45; parts = []; k = 0
    while k < len(e):
        j = k
        while j < len(e) and quiet[j] == quiet[k]: j += 1
        chunk = seg[k*int(.01*SR):j*int(.01*SR)]
        parts.append(chunk[:int(0.12*SR)] if quiet[k] and len(chunk) > int(0.2*SR) else chunk); k = j
    y = np.concatenate(parts)[:int(1.5*SR)]; y = fade(y, 0.003, 0.15); y = y*10**((-3-peak_db(y))/20); encode_ogg(y, out/"service.ogg")
    rep["common/service"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), src=f"717429 {t:.2f}-{t+2.6:.2f} (gaps shortened)")
    x = load(525268); y = fade(hp(x[int(2.30*SR):int(3.45*SR)], 120), 0.08, 0.35); y = to_rms(y, -20); encode_ogg(y, out/"bagempty.ogg")
    rep["common/bagempty"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), src="525268 2.30-3.45")
    # blade hitting a stone: metal ring pitched down a little + stone crack from a pick on rock
    m = hp(resample_ratio(load(432222, 0.0, 1.7), 0.8), 60); s = hp(load(558414, 0.40, 1.2), 80)
    def onset(z): return int(np.argmax(np.abs(z) > 0.2*np.max(np.abs(z)))) - int(0.003*SR)
    m = m[max(onset(m), 0):]; s = s[max(onset(s), 0):]
    m = m/np.max(np.abs(m)); s = s/np.max(np.abs(s))
    y = np.zeros(max(len(m), len(s))); y[:len(m)] += m; y[:len(s)] += 0.6*s; y = fade(y, 0.002, 0.25); y = y*10**((-2-peak_db(y))/20); encode_ogg(y, OUT/"mower"/"clang.ogg")
    rep["mower/clang"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), src="432222 0-1.7 x0.8 + 558414 0.4-1.2")
    return rep

def build_tool(tool):
    rep = {}; out = OUT/tool
    lo_hi = {"idle": (30, 120), "rev": (80, 320), "cut": (60, 320)} if tool != "mower" else {k: (8, 60) for k in ("idle", "rev", "cut")}
    for kind, tgt in (("idle", IDLE_DB), ("rev", REV_DB), ("cut", CUT_DB)):
        spec = LOOPS[tool][kind]; loop, info = build_loop(spec, tgt)
        p = out/f"{kind}.ogg"; encode_ogg(loop, p); s = stats(loop, *lo_hi[kind]); s.update(info); s["ver"] = verify(p, loop)
        s["src"] = f"{spec['src']} {spec['t0']}-{spec['t1']} x{spec.get('ratio',1)}"; rep[f"{tool}/{kind}"] = s
    for k, spec in enumerate(PULLS[tool], 1):
        y = do_pull(tool, k, spec); p = out/f"pull{k}.ogg"; encode_ogg(y, p)
        rep[f"{tool}/pull{k}"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), src=str(spec["pieces"]))
    y = do_start(tool, STARTS[tool]); encode_ogg(y, out/"start.ogg")
    rep[f"{tool}/start"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), tail_rms=float(rms_db(y[-int(.3*SR):])), src=str(STARTS[tool]["pieces"]))
    y = do_stop(tool, STOPS[tool]); encode_ogg(y, out/"stop.ogg")
    rep[f"{tool}/stop"] = dict(dur=len(y)/SR, rms=float(rms_db(y)), peak=float(peak_db(y)), src=str(STOPS[tool]["pieces"]))
    return rep

if __name__ == "__main__":
    download_sources()
    tools = sys.argv[1:] or list(LOOPS)
    with cf.ProcessPoolExecutor(6) as ex:
        fut = ex.submit(common); res = list(ex.map(build_tool, tools)) + [fut.result()]
    rep = {}; [rep.update(r) for r in res]
    (HERE/"src"/"report.json").write_text(json.dumps(rep, indent=1, default=float))
    for k, v in rep.items():
        s = f"{k:20s} dur={v['dur']:.2f} rms={v['rms']:.1f} pk={v['peak']:.1f}"
        if "f0" in v:
            sd = v["ver"]["seam_dec"]; s += f" f0={v['f0']:.1f}/{v['f0hi']:.1f} range={v['rms_range']:.1f} rho={v['rho']:.2f} seamD={sd['seam_spec_dist']:.1f}/ref{sd['ref_dist_med']:.1f}-{sd['ref_dist_p95']:.1f} lvl={sd['seam_lvl_dev']:+.1f} decErr={v['ver']['wave_err_db']:.0f}dB"
        if "tail_rms" in v: s += f" tail={v['tail_rms']:.1f}"
        print(s)
