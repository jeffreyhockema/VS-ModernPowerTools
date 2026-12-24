"""Builds docs/moddb-description.html: the ModDB description, one inline-styled block for the ModDB HTML editor.

    python tools/moddb/build_description.py [--img-base https://.../docs/moddb/img/] [--links https://github.com/<user>/<repo>]

By default the images and buttons point at the GitHub repository (jeffreyhockema/VS-ModernPowerTools, branch main).

The layout is the one of the Modern Arsenal and Modern Vehicles pages (hero, tagline, stat tiles, pre-release box, section
cards with image cards, the tool table, getting started, servers, notes and credits). ModDB only shows images from public
URLs, so the images point at the repository's raw files; the preview page uses the local copies.
It also writes docs/moddb/index.html, a preview of the page with the summary, a copy button and the gallery list.
The images are docs/moddb/img/*.jpg (1280x720, hero 1280x540). The hero is a render (tools/make_keyart.py); the others are
in-game screenshots (tools/shots/session.py).
"""
import argparse
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

INK, PAPER, LINE, DARK, GOLD, CREAM = "#23251f", "#fbfaf5", "#dcd8c8", "#22261f", "#d9a84a", "#e9e4d2"
BOX = f"margin: 20px 32px; background: #ffffff; border: 1px solid {LINE}; border-radius: 12px; overflow: hidden;"
HEAD = (f"padding: 12px 20px; background: {DARK}; color: {GOLD}; font-weight: 800; font-size: 1.05em; "
        f"letter-spacing: 0.02em; border-left: 6px solid {GOLD};")
GRID = "padding: 16px 20px; display: flex; flex-wrap: wrap; gap: 14px;"
CARD = "background: #f4f2e9; border: 1px solid #e3dfcf; border-radius: 10px; overflow: hidden;"
IMG = "display: block; width: 100%; height: auto;"
CAP = "padding: 10px 12px 12px; font-size: 0.92em;"
TD_HEAD = "padding: 7px 10px; border-top: 1px solid #e3dfcf; font-weight: bold; white-space: nowrap; vertical-align: top;"
TD = "padding: 7px 10px; border-top: 1px solid #e3dfcf; vertical-align: top;"
LI = "margin: 0 0 6px;"


def e(s):
    return html.escape(s, quote=False)


def build(img_base, links):
    ver = json.load(open(os.path.join(REPO, "modinfo.json"), encoding="utf-8"))["version"]
    img = lambda f: img_base + f  # noqa: E731

    def card(f, alt, title, text, cols=3):
        basis = {3: "calc(33.3% - 14px)", 2: "calc(50% - 14px)", 1: "100%"}[cols]
        mn = {3: 240, 2: 280, 1: 280}[cols]
        return (f'<div style="flex: 1 1 {basis}; min-width: {mn}px; {CARD}"><img style="{IMG}" src="{img(f)}" alt="{e(alt)}" width="1280" />\n'
                f'<div style="{CAP}"><strong style="font-size: 1.08em;">{e(title)}</strong><br />{text}</div>\n</div>')

    def section(title, inner):
        return f'<div style="{BOX}">\n<div style="{HEAD}">{e(title)}</div>\n{inner}\n</div>'

    def intro(text):
        return f'<div style="padding: 16px 20px 0;">\n<p style="margin: 0;">{text}</p>\n</div>\n'

    def grid(cards):
        return f'<div style="{GRID}">\n' + "\n".join(cards) + "\n</div>"

    def tile(n, label):
        return (f'<div style="flex: 1 1 calc(33.3% - 40px); min-width: 150px; background: {DARK}; color: {GOLD}; border-radius: 12px; padding: 14px 16px; text-align: center;">\n'
                f'<div style="font-size: 1.9em; font-weight: 800; line-height: 1.1;">{n}</div>\n'
                f'<div style="font-size: 0.9em; color: {CREAM}; margin-top: 4px;">{e(label)}</div>\n</div>')

    def button(href, text, primary=False):
        bg, weight = (GOLD, "bold") if primary else ("#fbf1da", "600")
        return (f'<a style="flex: 1 1 calc(33.3% - 40px); min-width: 150px; display: block; text-align: center; padding: 11px 14px; '
                f'background: {bg}; color: {DARK}; border-radius: 10px; font-weight: {weight}; text-decoration: none; border: 1px solid #e2c27c;" '
                f'href="{href}" target="_blank" rel="noopener">{e(text)}</a>')

    def ul(items):
        return '<ul style="margin: 0; padding-left: 20px;">\n' + "\n".join(f'<li style="{LI}">{i}</li>' for i in items) + "\n</ul>"

    out = []
    out.append(f'<div style="max-width: 1080px; margin: 0 auto; font-family: Inter, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif; '
               f'font-size: 16.5px; line-height: 1.65; color: {INK}; background: {PAPER}; border: 1px solid {LINE}; border-radius: 16px; '
               f'overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.07);"><img style="{IMG}" src="{img("hero.jpg")}" alt="Modern Power Tools" width="1280" />')
    out.append('<div style="padding: 28px 32px 8px;">')
    out.append('<p style="margin: 0 0 8px; font-size: 1.65em; font-weight: bold; line-height: 1.2; letter-spacing: -0.01em;">Pull the cord. Fell the tree.</p>')
    out.append('<p style="margin: 0 0 18px; font-size: 1.1em; color: #4b4e44;">Ten power tools for land, rock and wood. Seven run on petrol and start with a pull of the cord: '
               'a chainsaw that fells a whole tree in one cut, a pole saw, a string trimmer, a brush cutter, a push mower that bags its clippings, a jackhammer and a '
               'cut-off saw that lifts rock out in whole blocks. Three run on battery packs and are always ready: an angle grinder that chisels without a hammer, '
               'a circular saw that makes boards on the spot, and a reciprocating saw that takes ruins apart. Fuel cans, generators, chargers, bulbs and a work light '
               'keep them going.</p>')
    out.append('<div style="display: flex; flex-wrap: wrap; gap: 12px; margin: 0 0 16px;">')
    out.append(tile("10", "power tools, six colours each"))
    out.append(tile("1", "cut fells a whole tree"))
    out.append(tile("50", "blocks of power from a generator"))
    out.append("</div>")
    if links:
        out.append('<div style="display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 8px;">'
                   + " ".join([button(links + "#readme", "Player guide", True),
                               button(links + "#changelog", "Changelog"),
                               button(links + "/issues", "Report a bug")]) + "</div>")
    out.append('<p style="margin: 10px 0 0; font-size: 0.92em; color: #6b6e62;"><strong>Requires Vintage Story 1.22.</strong> '
               'Install on the server and on every client, with the same version for everyone. No other mods required.</p>')
    out.append("</div>")

    out.append('<div style="margin: 20px 32px; background: #fff1d6; border: 1px solid #e0a93a; border-radius: 12px; overflow: hidden;">\n'
               f'<div style="padding: 12px 20px; background: #e7a537; color: {DARK}; font-weight: 800; font-size: 1.05em; letter-spacing: 0.02em;">'
               f'Pre-release {e(ver)}, for testers</div>\n<div style="padding: 14px 20px 6px;">\n'
               '<p style="margin: 0 0 10px;"><strong>Back up your world</strong> and expect the balance, the fuel use and the sounds to keep changing until 1.0. '
               'Most wanted feedback: how fast the tools feel next to the game\'s own, how long a tank or a pack lasts in your play, the generators, the sounds, and '
               'multiplayer. Tell us in the comments.</p>\n</div>\n</div>')

    out.append(section("Trees and brush", intro(
        "Hold the left mouse button: a cold engine takes a pull or two of the cord, then the button is the throttle. "
        "An engine stops by itself after twelve seconds of idling, under water, and when you put the tool away.") + grid([
        card("01-chainsaw.jpg", "The chainsaw biting into an oak trunk", "Chainsaw",
             "One cut at the trunk brings the whole tree down: logs, branches and leaves. It saws single logs and clears leaves too. Keep it out of stone.", cols=1),
        card("02-polesaw.jpg", "The pole saw reaching into a tree", "Pole saw",
             "Reaches 7.5 blocks: branches and leaves without a ladder. What it would cut is outlined."),
        card("03-trimmer.jpg", "Trimming a meadow with the string trimmer", "String trimmer",
             "Trims grass and soft plants all around where you point it, down to a stubble that grows back."),
        card("04-brushcutter.jpg", "Clearing brush with the brush cutter", "Brush cutter",
             "A wider sweep, down to the ground. Also takes reeds, bushes, saplings, vines and leaves, and harvests ripe crops while it spares the unripe ones."),
    ])))

    out.append(section("The lawn mower", intro(
        "Set it down, take the handle and walk. It mows what is under the deck and keeps the clippings as dry grass in its bag. "
        "It climbs steps and stops at walls and deep drops; loose stones are bad for it.") + grid([
        card("05-mower.jpg", "Pushing the lawn mower along freshly mown lanes", "Mowing",
             "Right-click with an empty hand to take the handle and hold the left button to start it. Sneak and right-click empties the bag, "
             "and picks the mower up once the bag is empty.", cols=1),
    ])))

    out.append(section("Rock and masonry", grid([
        card("06-jackhammer.jpg", "Breaking rock with the jackhammer", "Jackhammer",
             "Breaks rock, ore and soil a quarter faster than a steel pickaxe, and masonry into loose bricks and stones. "
             "Where cave-ins are on, the pounding can bring an unsupported roof down.", cols=2),
        card("07-cutoffsaw.jpg", "Cutting a rock block out with the cut-off saw", "Cut-off saw",
             "Cuts rock out in whole blocks, without freeing all six sides first, in about five seconds each. Ore drops as usual.", cols=2),
    ])))

    out.append(section("Battery tools", intro(
        "No cord to pull: a cordless tool runs as soon as you press the button, for as long as its pack has charge. "
        "Put the tool and a fresh pack in the crafting grid and the old pack comes back out with its charge.") + grid([
        card("08-grinder.jpg", "Grinding notches into a rock block", "Angle grinder",
             "A chisel without a hammer: hold the button and the disc takes voxel after voxel. Cuts metal blocks, and turns metal items into bits in the crafting grid."),
        card("09-circularsaw.jpg", "Sawing logs with the circular saw", "Circular saw",
             "On a block in the world: a log becomes 12 boards, a debarked log 3 support beams, planks 2 slabs. Any saw recipe in the grid."),
        card("10-recipsaw.jpg", "Cutting through a plank wall with the reciprocating saw", "Reciprocating saw",
             "Takes apart wood, furniture, metal fittings and ruins. Half of the ruin clutter comes down in one piece."),
    ])))

    out.append(section("Fuel and power", intro(
        "The tools never wear out: their bar is the fuel in the tank or the charge of the pack. An empty tool stays whole but will not run. "
        "Fill the cans from a barrel or bucket of petrol, or of Aqua Vitae, which goes 60% as far; traders sell full ones, and other mods' petrol counts too. "
        "A running generator powers everything within 50 blocks, and burns more the more it powers.") + grid([
        card("11-camp-night.jpg", "A generator camp at night, lit by bulbs and a work light", "Power without wires",
             "Bulbs hang under any block and light up, with a faint hum, while a generator in reach runs. The work light runs on a generator, or on its own pack.", cols=1),
        card("12-gear.jpg", "The large and the small generator, a charger, a battery pack, the work light, a fuel can and a jerrycan", "The kit",
             "The small generator is quiet and runs about four game days on its 3.6 L at full load; the large one holds 25 L and powers a whole camp. "
             "The charger fills a pack while a generator in reach runs. Fuel comes in a 5 L can or a 20 L jerrycan, charge in packs of 2 and 5 Ah, "
             "and a flashlight runs twenty game hours on a large pack.", cols=1),
    ])))

    out.append(section("Put them away", grid([
        card("13-rack.jpg", "Power tools on two tool racks, leaning on a wall and laid down, with the mower", "Racks and walls",
             "All but the mower hang on a tool rack. Sneak and right-click leans a trimmer, brush cutter or pole saw on a wall, and lays the others down.", cols=2),
        card("14-six-colours.jpg", "Six lawn mowers in six colours", "Six colours",
             "Red, orange, yellow, green, blue and black, for every tool. The leather in the recipe picks the paint.", cols=2),
    ])))

    rows = [
        ("Chainsaw", "Petrol", "Fells whole trees, saws logs, clears leaves", "500 logs"),
        ("Pole saw", "Petrol", "Branches and leaves up to 7.5 blocks away", "500 logs"),
        ("String trimmer", "Petrol", "Grass and soft plants, down to a stubble", "1500 plants"),
        ("Brush cutter", "Petrol", "Grass, brush, saplings, vines, leaves; ripe crops", "1500 plants"),
        ("Lawn mower", "Petrol", "Mows under its deck, bags the clippings", "3000 grass"),
        ("Jackhammer", "Petrol", "Rock, ore and soil; masonry into bricks and stones", "1500 rock"),
        ("Cut-off saw", "Petrol", "Rock out in whole blocks", "120 blocks"),
        ("Angle grinder", "Battery", "Chisels without a hammer, cuts metal", "2000 voxels"),
        ("Circular saw", "Battery", "Boards, beams and slabs in place; a saw in the grid", "300 blocks"),
        ("Reciprocating saw", "Battery", "Wood, furniture, fittings and ruins", "300 blocks"),
    ]
    th = f"padding: 7px 10px; text-align: left; color: {DARK};"
    table = ('<table style="width: 100%; border-collapse: collapse; font-size: 0.95em;">\n<tbody>\n'
             '<tr>' + "".join(f'<th style="{th}">{n}</th>' for n in ("", "Runs on", "What it does", "A tank or large pack lasts")) + "</tr>\n"
             + "\n".join(f'<tr><td style="{TD_HEAD}">{r[0]}</td>' + "".join(f'<td style="{TD}">{c}</td>' for c in r[1:]) + "</tr>" for r in rows)
             + "\n</tbody>\n</table>\n"
             '<p style="margin: 10px 0 0; font-size: 0.9em; color: #6b6e62;">About, with <code>FuelUse</code> at 1. A small pack holds 40% of a large one. '
             'The saws and the jackhammer follow the world\'s tool mining speed and a class\'s mining speed.</p>')
    out.append(section("All ten tools", '<div style="padding: 16px 20px 10px; overflow-x: auto;">\n' + table + "\n</div>"))

    pre = "margin: 0; padding: 10px 12px; background: #f4f2e9; border: 1px solid #e3dfcf; border-radius: 8px; font-family: Consolas, monospace; font-size: 0.95em; line-height: 1.35;"

    def recipes(grids):
        return ('<div style="display: flex; flex-wrap: wrap; gap: 12px; margin: 8px 0 6px;">'
                + "".join(f'<div style="flex: 1 1 110px;"><strong>{n}</strong><pre style="{pre}">{g}</pre></div>' for n, g in grids) + "</div>")
    tools = recipes([("Chainsaw", ". L S\nC G S\n. S S"), ("Pole saw", "C . L\nR R G\n. . S"), ("Trimmer", ". . L\nR R G\nT . P"),
                     ("Brush cutter", ". R L\nR R G\nS . S"), ("Lawn mower", ". L R\nP G R\nP P P"), ("Jackhammer", "R L S\nS G S\nR S ."),
                     ("Cut-off saw", "D L S\nD G S\n. S S"), ("Angle grinder", "D P L\n. G R"), ("Circular saw", "L P R\nP G ."), ("Recip. saw", "R P L\n. G P")])
    power = recipes([("Fuel can", "R\nP"), ("Jerrycan", "P R\nP P"), ("Pack 2 Ah", "C L S"), ("Pack 5 Ah", "C L S\nC L S"), ("Flashlight", "Q L\nP C"),
                     ("Small gen.", "P L P\nP G P\n. C ."), ("Large gen.", "S L S\nS G S\nC R C"), ("Charger", "C P C"), ("Work light", "Q C Q\n. R .\nR . R"),
                     ("Bulb (2)", "Q\nC\nT")])
    controls = [
        ("Use a tool", "Hold the left mouse button. A petrol engine pulls its cord until it catches, then the button is the throttle"),
        ("Angle grinder", "One press starts one new block; right-click fills back in; the tool mode key (F) sets the size"),
        ("Fill up", "Petrol tool + fuel can or jerrycan in the crafting grid; cordless tool + pack swaps the pack"),
        ("Fill a can", "Right-click a barrel or bucket of petrol or Aqua Vitae with it"),
        ("Generator", "Right-click with a can to pour fuel in, with an empty hand to start or stop it"),
        ("Charger, work light", "Right-click with a pack to put it in, with an empty hand to take it off or switch the light"),
        ("Flashlight", "Right-click to switch it"),
        ("Lawn mower", "Right-click a block to set it down; right-click with an empty hand to take or let go of the handle; hold the left button to start"),
        ("Put away", "Sneak + right-click: leans the long tools on a wall, lays the others down. All but the mower hang on a tool rack"),
    ]
    ctable = ('<table style="width: 100%; border-collapse: collapse; font-size: 0.95em;">\n<tbody>\n'
              + "\n".join(f'<tr><td style="{TD_HEAD}">{a}</td><td style="{TD}">{b}</td></tr>' for a, b in controls) + "\n</tbody>\n</table>")
    note = 'style="margin: 0 0 10px; font-size: 0.9em; color: #6b6e62;"'
    out.append(section("Getting started", '<div style="padding: 16px 20px 10px;">\n'
                       '<p style="margin: 0 0 6px;"><strong>Creative:</strong> open the "Modern Power Tools" tab. No fuel is used in creative.</p>\n'
                       '<p style="margin: 0 0 6px;"><strong>Survival:</strong> craft them in a 3&times;3 grid. The leather\'s colour picks the paint; plain leather gives red.</p>\n'
                       + tools +
                       f'\n<p {note}>L leather, G temporal gear, S steel plate, P iron plate, C steel chain, R rod (iron for the trimmer, the mower and the battery tools, steel for the rest), '
                       'T 4 flax twine, D 4 crushed quartz (2 for the grinder)</p>\n'
                       + power +
                       f'\n<p {note}>R 2 resin (fuel can) or iron rod, P iron plate, C copper plate, L lead plate (packs) or leather, S 2 sulfur powder (packs) or steel plate, '
                       'Q clear quartz, G temporal gear, T flax twine</p>\n' + ctable + "\n</div>"))

    out.append(section("Servers and other mods", '<div style="padding: 16px 20px 10px;">\n'
                       '<p style="margin: 0 0 10px;">Server settings are in <code>ModConfig/outdoorpower.json</code>: <code>FuelUse</code> (0 turns fuel off, 2 makes every tool twice as thirsty), '
                       'the liquids that run the engines, the generators\' reach, the saw speed, idle shut-off, damage to creatures, the largest tree the chainsaw fells, cave-ins and more. '
                       'Engine volume, particles and screen shake are in each player\'s own <code>ModConfig/outdoorpower-client.json</code>. '
                       'Land claims, PvP rules and reinforced blocks are respected.</p>\n'
                       + ul([
                           "<strong>Electrical Progressive:</strong> lay its 128 V cable up to a generator and the generator feeds that network with what it has left over; "
                           "that mod's charger fills our battery packs too.",
                           "<strong>Real World:</strong> fuel cans turn up in its ruins, most of all at petrol stations, car repair and hardware shops; "
                           "<code>RuinFuelLootMult</code> sets how often.",
                           "<strong>Modern Vehicles:</strong> its engines run on our petrol and its golf cart on our packs, and its tool trailer carries the tools.",
                           "<strong>Petrol from other mods</strong> (Vintage Engineering, Petroleum Age, Hex's Mechworks, Tillerworks) fills the cans.",
                       ]) + "\n</div>"))

    notes = [
        f"Built for Vintage Story 1.22. Version {e(ver)} is a pre-release for testers.",
        "The sounds are cut from real recordings of chainsaws, trimmers, mowers, saws and generators, all CC0 from Freesound; every one is listed in <code>CREDITS.md</code>.",
        "The picture at the top is a render of the game models; the others are in-game screenshots.",
    ] + ([f'Open source (<a style="color: #9a6f14; font-weight: 600;" href="{links}" target="_blank" rel="noopener">GitHub</a>): the code is GPL-3.0, and the models, textures, sounds and text are CC BY-SA 4.0. Third-party credits are in <code>CREDITS.md</code> inside the download.'] if links else []) + [
        "Yes, this was \"Built by AI\", but it didn't do it alone.",
    ]
    out.append(f'<div style="{BOX}">\n<div style="{HEAD}">Notes and credits</div>\n<div style="padding: 16px 20px 10px;">\n' + ul(notes)
               + '\n</div>\n<p style="margin: 0 20px 16px; font-size: 0.95em;">Bug reports, pictures of your cleared land and opinions on the balance are very welcome.</p>\n</div>')
    out.append("</div>")
    return "\n".join(out) + "\n"


GITHUB = "https://github.com/jeffreyhockema/VS-ModernPowerTools"
GITHUB_RAW = "https://raw.githubusercontent.com/jeffreyhockema/VS-ModernPowerTools/main/"
SUMMARY = "Ten power tools for land, rock and wood: chainsaws, trimmers, a push mower, a jackhammer and cordless saws, with fuel, battery packs and generators."
GALLERY = [  # the images for ModDB's own image gallery, in upload order, with their captions
    ("hero.jpg", "Modern Power Tools (render)"),
    ("01-chainsaw.jpg", "The chainsaw fells a whole tree in one cut"),
    ("05-mower.jpg", "Mowing lanes with the push mower"),
    ("11-camp-night.jpg", "A generator camp at night"),
    ("06-jackhammer.jpg", "The jackhammer in rock"),
    ("07-cutoffsaw.jpg", "The cut-off saw lifts rock out in whole blocks"),
    ("02-polesaw.jpg", "The pole saw takes branches out of reach"),
    ("03-trimmer.jpg", "The string trimmer"),
    ("04-brushcutter.jpg", "The brush cutter"),
    ("08-grinder.jpg", "The angle grinder chisels without a hammer"),
    ("09-circularsaw.jpg", "The circular saw"),
    ("10-recipsaw.jpg", "The reciprocating saw"),
    ("12-gear.jpg", "Generators, charger, work light and cans"),
    ("13-rack.jpg", "Racks and walls"),
    ("14-six-colours.jpg", "Six colours"),
]


def preview_page(desc):
    """docs/moddb/index.html: the description as ModDB shows it, with the summary, a copy button and the gallery list."""
    gal = "\n".join(f'<li><a href="img/{f}" target="_blank"><img src="img/{f}" alt="" loading="lazy"></a><span>{e(c)}</span></li>' for f, c in GALLERY)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Modern Power Tools ModDB Page</title>
<meta name="claude:search" content="A preview of the ModDB mod page for Modern Power Tools, a Vintage Story mod of petrol and battery power tools. It shows the page as it will look, with screenshots of chainsaws, a mower, a jackhammer and cordless saws, plus buttons to copy the description HTML and summary and a list of gallery pictures to upload.">
<link rel="artifact-thumbnail" href="img/hero.jpg">
<style>
  :root {{ color-scheme: light; }}
  body {{ margin: 0; background: #ecebe4; color: #23251f; font-family: Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
  .kit {{ max-width: 1080px; margin: 0 auto; padding: 22px 16px 10px; }}
  .kit h1 {{ font-size: 1.15rem; margin: 0 0 4px; }}
  .kit p {{ margin: 0 0 12px; font-size: 0.92rem; color: #4b4e44; line-height: 1.5; }}
  .row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 0 0 12px; }}
  .summary {{ flex: 1 1 420px; background: #fbfaf5; border: 1px solid #dcd8c8; border-radius: 10px; padding: 9px 12px; font-size: 0.95rem; }}
  input {{ flex: 1 1 420px; font: inherit; font-size: 0.9rem; padding: 9px 12px; border: 1px solid #dcd8c8; border-radius: 10px; background: #fff; }}
  button {{ font: inherit; font-weight: 700; font-size: 0.9rem; padding: 9px 16px; border-radius: 10px; border: 1px solid #c99a3c; background: #d9a84a; color: #22261f; cursor: pointer; }}
  button:focus-visible, input:focus-visible {{ outline: 3px solid #22261f; outline-offset: 2px; }}
  .note {{ font-size: 0.85rem; color: #6b6e62; min-height: 1.2em; }}
  .page {{ padding: 6px 16px 30px; }}
  details {{ max-width: 1080px; margin: 0 auto 40px; padding: 0 16px; }}
  summary {{ cursor: pointer; font-weight: 700; margin: 0 0 10px; }}
  ol {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; padding: 0; list-style: none; counter-reset: g; }}
  ol li {{ counter-increment: g; font-size: 0.85rem; }}
  ol li img {{ display: block; width: 100%; border-radius: 8px; }}
  ol li span::before {{ content: counter(g) ". "; font-weight: 700; }}
</style>
</head>
<body>
<div class="kit">
  <h1>Modern Power Tools: the ModDB page</h1>
  <p>Below is the description exactly as it goes into ModDB's HTML editor, laid out like the Modern Arsenal and Modern Vehicles pages. The copied
  HTML loads its images from the address below (the GitHub repository); the same text is in docs/moddb-description.html.</p>
  <div class="row"><div class="summary" id="sum">{e(SUMMARY)}</div><button type="button" id="copySum">Copy summary</button></div>
  <div class="row"><input id="base" type="url" value="{GITHUB_RAW}docs/moddb/img/" placeholder="Public address of the img folder" aria-label="Public address of the image folder"><button type="button" id="copyDesc">Copy description HTML</button></div>
  <div class="note" id="note" role="status"></div>
</div>
<div class="page" id="desc">
{desc}</div>
<details>
<summary>Gallery uploads, in order ({len(GALLERY)} images, 1280&times;720; the hero is 1280&times;540)</summary>
<ol>
{gal}
</ol>
</details>
<script>
const note = document.getElementById('note');
async function put(text, what) {{
  try {{ await navigator.clipboard.writeText(text); note.textContent = what + ' copied.'; }}
  catch (err) {{ note.textContent = 'The browser blocked the clipboard: select the text and copy it by hand.'; }}
}}
document.getElementById('copySum').addEventListener('click', () => put(document.getElementById('sum').textContent, 'Summary'));
document.getElementById('copyDesc').addEventListener('click', () => {{
  let base = document.getElementById('base').value.trim();
  if (!base) {{ note.textContent = 'Paste the public address of the img folder first; without it ModDB shows no images.'; return; }}
  if (!base.endsWith('/')) base += '/';
  put(document.getElementById('desc').innerHTML.trim().split('src="img/').join('src="' + base), 'Description HTML');
}});
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--img-base", default=GITHUB_RAW + "docs/moddb/img/", help="the public folder of docs/moddb/img (trailing slash)")
    ap.add_argument("--links", default=GITHUB, help="the public repository, for the guide / changelog / bug buttons ('' for none)")
    ap.add_argument("--out", default=os.path.join(REPO, "docs", "moddb-description.html"))
    a = ap.parse_args()
    links = a.links.rstrip("/") if a.links else None
    s = build(a.img_base, links)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print(a.out, len(s), "chars")
    missing = [f for f, _ in GALLERY if not os.path.exists(os.path.join(REPO, "docs", "moddb", "img", f))]
    if missing:
        print("missing images:", " ".join(missing))
    page = os.path.join(REPO, "docs", "moddb", "index.html")
    with open(page, "w", encoding="utf-8", newline="\n") as f:
        f.write(preview_page(build("img/", links)))
    print(page)


if __name__ == "__main__":
    main()
