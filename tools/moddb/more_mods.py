"""The "More mods by eXception386" strip at the end of every one of our ModDB pages: a row of linked logos.

    python tools/moddb/more_mods.py --page backrooms            prints the strip for that mod's page, in its colours
    python tools/moddb/more_mods.py --logos <folder>            refreshes docs/moddb/img/more/ from <folder>/<key>.png

build_description.py puts the strip on the Modern Power Tools page. All the pages load the logos from this repository, so
a changed logo or a new one is pushed once and shows on all of them. A mod's own page leaves that mod out.
"""
import argparse
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.abspath(os.path.join(HERE, "..", "..", "docs", "moddb", "img", "more"))
RAW = "https://raw.githubusercontent.com/jeffreyhockema/VS-ModernPowerTools/main/docs/moddb/img/"

MODS = [  # key (also the logo's file name), name, address on mods.vintagestory.at (None: no page yet), one line
    ("powertools", "Modern Power Tools", None, "Ten petrol and cordless tools, from chainsaw to jackhammer."),
    ("arsenal", "Modern Arsenal", "modernarsenal", "Thirty real firearms. You cast, prime and load every round."),
    ("vehicles", "Modern Vehicles", "modernvehicles", "Dirt bikes, buggies, a pickup and trailers on real suspension."),
    ("realworld", "Real World", "realworld", "The real West Coast at full size, a hundred years after people."),
    ("florafauna", "Real World: Flora & Fauna", "realworldassets", "The West Coast's trees, plants, birds and animals, in any world."),
    ("backrooms", "Backrooms: Survival Story", "backrooms", "Wake up with nothing and make a life in the endless rooms."),
]
# Each page's own colours: heading background, heading text, box line, card background, card line, link
MODERN = ("#22261f", "#d9a84a", "#dcd8c8", "#f4f2e9", "#e3dfcf", "#23251f")
THEMES = {
    "powertools": MODERN, "arsenal": MODERN, "vehicles": MODERN,
    "realworld": ("#1c2a2e", "#8fcfc0", "#d5dbd2", "#eef2ec", "#d5dbd2", "#1f2a2a"),
    "florafauna": ("#1f2a1c", "#bcd77f", "#d9dcc8", "#f1f3e6", "#d9dcc8", "#22281e"),
    "backrooms": ("#2b2722", "#f3d56b", "#e3d9bd", "#faf5e4", "#e3d9bd", "#2a2620"),
}


def strip(page, img_base=RAW):
    head_bg, head, line, bg, card_line, ink = THEMES[page]
    cards = []
    for key, name, slug, text in MODS:
        if key == page or not slug:
            continue
        cards.append(
            f'<a style="flex: 1 1 calc(20% - 12px); min-width: 130px; max-width: 235px; display: block; background: {bg}; border: 1px solid {card_line}; '
            f'border-radius: 10px; overflow: hidden; color: {ink}; text-decoration: none;" '
            f'href="https://mods.vintagestory.at/{slug}" target="_blank" rel="noopener">'
            f'<img style="display: block; width: 100%; height: auto;" src="{img_base}more/{key}.jpg" alt="{html.escape(name)}" width="480" />'
            f'<span style="display: block; padding: 8px 10px 10px; font-size: 0.85em; line-height: 1.4;">'
            f'<strong>{html.escape(name)}</strong><br />{html.escape(text, quote=False)}</span></a>')
    return (f'<div style="margin: 20px 3%; background: #ffffff; border: 1px solid {line}; border-radius: 12px; overflow: hidden;">\n'
            f'<div style="padding: 12px 20px; background: {head_bg}; color: {head}; font-weight: 800; font-size: 1.05em; '
            f'letter-spacing: 0.02em; border-left: 6px solid {head};">More mods by eXception386</div>\n'
            f'<div style="padding: 16px 20px; display: flex; flex-wrap: wrap; justify-content: center; gap: 12px;">\n' + "\n".join(cards) + "\n</div>\n</div>")


def save_logos(src):
    from PIL import Image
    os.makedirs(IMG_DIR, exist_ok=True)
    for key, *_ in MODS:
        f = os.path.join(src, key + ".png")
        if not os.path.exists(f):
            print("no", f)
            continue
        im = Image.open(f).convert("RGB")
        im = im.crop((0, 0, im.width, im.width * 2 // 3)).resize((480, 320), Image.LANCZOS)  # a square cover keeps its top, with the title
        im.save(os.path.join(IMG_DIR, key + ".jpg"), quality=90, optimize=True, progressive=True)
        print("saved", key)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--page", choices=list(THEMES))
    ap.add_argument("--logos", help="folder with <key>.png logos, 480x320 or square")
    a = ap.parse_args()
    if a.logos:
        save_logos(a.logos)
    if a.page:
        print(strip(a.page))
