#!/usr/bin/env python3
"""Generate Elgato Marketplace Maker Console assets for WorkspaceDeck.

Outputs exact Maker Console required sizes in marketplace/:
  - app-icon-288x288.png (288x288 PNG)
  - thumbnail-1920x960.png (1920x960 PNG)
  - gallery-1-auto-switch-flow-1920x960.png (1920x960 PNG)
  - gallery-2-xl-sheets-deck-1920x960.png (1920x960 PNG)
  - gallery-3-seven-apps-five-decks-1920x960.png (1920x960 PNG)
"""

from pathlib import Path
from PIL import Image, ImageDraw

from build_plugin import _make_plugin_icon
from builder.apps import APPS
from builder.icons import COLORS, FONT_BOLD, draw_centered_text, font, render_icon, tint

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "marketplace"
OUT.mkdir(parents=True, exist_ok=True)


def _bg_canvas(w=1920, h=960):
    img = Image.new("RGBA", (w, h), (9, 13, 19, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([34, 34, w - 34, h - 34], radius=32, fill=(14, 20, 29, 255), outline=(36, 50, 68, 255), width=3)
    return img, d


def _paste_rounded(canvas: Image.Image, tile: Image.Image, x: int, y: int, sz: int, rad: int = 16):
    t = tile.resize((sz, sz), Image.Resampling.LANCZOS)
    mask = Image.new("L", (sz, sz), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, sz, sz], radius=rad, fill=255)
    canvas.paste(t, (x, y), mask)


def make_thumbnail():
    img, d = _bg_canvas()
    emblem = _make_plugin_icon(230)
    img.paste(emblem, (110, 120), emblem)

    d.text((385, 132), "WorkspaceDeck", font=font(FONT_BOLD, 24), fill=(248, 250, 252, 255))
    d.text((388, 256), "Auto-Switching Google Workspace Plugin for Stream Deck", font=font(FONT_BOLD, 9.2), fill=(148, 163, 184, 255))
    d.text((388, 314), "Zero Browser Extensions  ·  100% Local  ·  7 Workspace Apps  ·  5 Stream Decks", font=font(FONT_BOLD, 6.2), fill=(134, 239, 172, 255))

    # 7 app cards across bottom
    apps = [
        ("Sheets",   "sheets", "2 Pages"),
        ("Docs",     "docs",   "2 Pages"),
        ("Slides",   "slides", "2 Pages"),
        ("Gmail",    "gmail",  "2 Pages"),
        ("Calendar", "cal",    "2 Pages"),
        ("Drive",    "drive",  "2 Pages"),
        ("Meet",     "meet",   "2 Pages"),
    ]
    cw, ch, gap = 224, 295, 22
    sx = (1920 - (7 * cw + 6 * gap)) // 2
    sy = 465
    for i, (name, ckey, sub) in enumerate(apps):
        x0 = sx + i * (cw + gap)
        col = COLORS[ckey]
        d.rounded_rectangle([x0, sy, x0 + cw, sy + ch], radius=24, fill=(19, 26, 36, 255), outline=col + (255,), width=3)
        d.rounded_rectangle([x0 + 58, sy + 18, x0 + cw - 58, sy + 26], radius=4, fill=col + (255,))
        draw_centered_text(d, name, x0 + cw / 2, sy + 120, font(FONT_BOLD, 8.2), (248, 250, 252, 255))
        d.rounded_rectangle([x0 + 44, sy + 186, x0 + cw - 44, sy + 236], radius=25, fill=tint(col, 0.22, (16, 22, 28)), outline=col + (180,), width=2)
        draw_centered_text(d, sub, x0 + cw / 2, sy + 211, font(FONT_BOLD, 5.2), col + (255,))

    draw_centered_text(d, "321 Dark-Glass Icons  ·  Native Windows & macOS Shortcuts  ·  0% Idle CPU", 960, 845, font(FONT_BOLD, 5.6), (148, 163, 184, 255))
    img.convert("RGB").save(OUT / "thumbnail-1920x960.png", optimize=True)


def make_gallery_1_flow():
    img, d = _bg_canvas()
    draw_centered_text(d, "True Tab-Aware Auto-Switching (Zero Browser Extensions)", 960, 102, font(FONT_BOLD, 10.2), (244, 248, 252, 255))
    draw_centered_text(d, "Elgato Smart Profiles only see chrome.exe — WorkspaceDeck flips pages the instant you change tabs", 960, 162, font(FONT_BOLD, 5.3), (148, 163, 184, 255))

    rows = [
        ("Q4 Budget 2026 - Google Sheets - Chrome",       "Sheets Page 1",   COLORS["sheets"], ["New Sheet", "Paste Val", "Currency", "Formulas"]),
        ("Product Roadmap - Google Docs - Edge",          "Docs Page 1",     COLORS["docs"],   ["Heading 1", "Bullets", "Comment", "Word Count"]),
        ("Inbox (14) - Gmail - Firefox",                  "Gmail Page 1",    COLORS["gmail"],  ["Compose", "Archive", "Snooze", "Reply All"]),
        ("Meet - abc-defg-hij - Google Chrome",           "Meet Live Call",  COLORS["meet"],   ["Mic Mute", "Camera", "Raise Hand", "Captions"]),
    ]
    sy = 228
    for idx, (tab_title, target, col, keys) in enumerate(rows):
        y = sy + idx * 165
        # Left: Browser Tab box
        d.rounded_rectangle([96, y, 820, y + 128], radius=20, fill=(18, 25, 34, 255), outline=(51, 65, 85, 255), width=2)
        d.rounded_rectangle([120, y + 20, 270, y + 54], radius=12, fill=tint(col, 0.25, (18, 25, 34)), outline=col + (255,), width=2)
        draw_centered_text(d, "ACTIVE TAB", 195, y + 37, font(FONT_BOLD, 3.8), col + (255,))
        d.text((120, y + 70), tab_title, font=font(FONT_BOLD, 5.1), fill=(241, 245, 249, 255))

        # Arrow
        d.line([(848, y + 64), (968, y + 64)], fill=col + (255,), width=7)
        d.polygon([(992, y + 64), (956, y + 44), (956, y + 84)], fill=col + (255,))

        # Right: Stream Deck Flip Box
        d.rounded_rectangle([1018, y, 1824, y + 128], radius=20, fill=(18, 25, 34, 255), outline=col + (255,), width=3)
        d.text((1048, y + 20), f"Instant Flip → {target}", font=font(FONT_BOLD, 5.4), fill=col + (255,))
        kx = 1048
        for k in keys:
            d.rounded_rectangle([kx, y + 68, kx + 172, y + 110], radius=10, fill=tint(col, 0.16, (14, 20, 29)), outline=col + (160,), width=2)
            draw_centered_text(d, k, kx + 86, y + 89, font(FONT_BOLD, 4.1), (241, 245, 249, 255))
            kx += 188

    img.convert("RGB").save(OUT / "gallery-1-auto-switch-flow-1920x960.png", optimize=True)


def make_gallery_2_xl_sheets():
    img, d = _bg_canvas()
    draw_centered_text(d, "321 Dark-Glass Icons — Ready Out of the Box", 960, 96, font(FONT_BOLD, 10.2), (244, 248, 252, 255))
    draw_centered_text(d, "4x Supersampled Icons  ·  Scoped Intra-App Pagination  ·  Preserves Page 2 While Staying on the Same App", 960, 152, font(FONT_BOLD, 5.0), (148, 163, 184, 255))

    _, specs = APPS["sheets"]["layouts"]["xl"][0]
    ksz, gap = 148, 16
    gw = 8 * ksz + 7 * gap
    gh = 4 * ksz + 3 * gap
    bx0 = (1920 - gw) // 2 - 28
    by0 = 198
    d.rounded_rectangle([bx0, by0, bx0 + gw + 56, by0 + gh + 56], radius=28, fill=(17, 20, 26, 255), outline=(48, 60, 76, 255), width=3)

    gx0, gy0 = bx0 + 28, by0 + 28
    for idx, spec in enumerate(specs):
        c, r = idx % 8, idx // 8
        x = gx0 + c * (ksz + gap)
        y = gy0 + r * (ksz + gap)
        d.rounded_rectangle([x - 3, y - 3, x + ksz + 3, y + ksz + 3], radius=16, fill=(6, 8, 11, 255))
        tile = render_icon(spec.label, spec.glyph, spec.cat)
        _paste_rounded(img, tile, x, y, ksz, 14)

    img.convert("RGB").save(OUT / "gallery-2-xl-sheets-deck-1920x960.png", optimize=True)


def make_gallery_3_devices():
    img, d = _bg_canvas()
    draw_centered_text(d, "All 5 Stream Deck Models  ·  Windows & macOS", 960, 102, font(FONT_BOLD, 10.2), (244, 248, 252, 255))
    draw_centered_text(d, "One unified multi-page profile auto-installed for your connected deck and OS", 960, 162, font(FONT_BOLD, 5.4), (148, 163, 184, 255))

    devs = [
        ("Stream Deck XL",    "8x4 · 14 Pages", (34, 197, 94),  "2 pages per app · 448 wired actions"),
        ("Stream Deck MK.2",  "5x3 · 21 Pages", (59, 130, 246), "3 pages per app · 315 wired actions"),
        ("Stream Deck +",     "4x2 · 28 Pages", (245, 158, 11), "4 pages per app · 224 wired actions"),
        ("Stream Deck Neo",   "4x2 · 28 Pages", (20, 184, 166), "4 pages per app · 224 wired actions"),
        ("Stream Deck Mini",  "3x2 · 28 Pages", (168, 85, 247), "4 pages per app · 168 wired actions"),
    ]
    cw, ch, gap = 334, 420, 24
    sx = (1920 - (5 * cw + 4 * gap)) // 2
    sy = 246
    for i, (title, sub, col, desc) in enumerate(devs):
        x0 = sx + i * (cw + gap)
        d.rounded_rectangle([x0, sy, x0 + cw, sy + ch], radius=24, fill=(19, 26, 36, 255), outline=col + (255,), width=3)
        d.rounded_rectangle([x0 + 90, sy + 18, x0 + cw - 90, sy + 26], radius=4, fill=col + (255,))
        draw_centered_text(d, title, x0 + cw / 2, sy + 122, font(FONT_BOLD, 6.8), (248, 250, 252, 255))
        d.rounded_rectangle([x0 + 44, sy + 184, x0 + cw - 44, sy + 238], radius=27, fill=tint(col, 0.22, (16, 22, 28)), outline=col + (200,), width=2)
        draw_centered_text(d, sub, x0 + cw / 2, sy + 211, font(FONT_BOLD, 5.2), col + (255,))
        draw_centered_text(d, desc, x0 + cw / 2, sy + 318, font(FONT_BOLD, 4.1), (203, 213, 225, 255))

    draw_centered_text(d, "100% Local Matching  ·  Zero Extensions  ·  Zero Cloud  ·  MIT Open Source", 960, 770, font(FONT_BOLD, 6.0), (134, 239, 172, 255))
    img.convert("RGB").save(OUT / "gallery-3-seven-apps-five-decks-1920x960.png", optimize=True)


def main():
    _make_plugin_icon(288).save(OUT / "app-icon-288x288.png", optimize=True)
    make_thumbnail()
    make_gallery_1_flow()
    make_gallery_2_xl_sheets()
    make_gallery_3_devices()
    for f in sorted(OUT.glob("*.png")):
        im = Image.open(f)
        print(f"  {f.name}: {im.size[0]}x{im.size[1]} ({f.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
