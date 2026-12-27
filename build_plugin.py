#!/usr/bin/env python3
"""Build script & packager for WorkspaceDeck (io.github.prgrow.workspacedeck.sdPlugin).

Generates:
  1. Plugin, category, sidebar action, and default key PNG icons (1x & @2x) in plugin/imgs/
  2. 10 unified multi-page Stream Deck v2.0 profiles (5 devices x 2 OSes) in plugin/profiles/
  3. plugin/bin/page-map.json mapping each (device, app) -> 0-based landing page index
  4. plugin/bin/win-watcher.exe (compiled from src/WinWatcher.cs via csc.exe on Windows)
  5. dist/WorkspaceDeck.streamDeckPlugin (ready-to-install Stream Deck plugin archive)
  6. assets/workspacedeck-banner.png (README hero graphic)
"""

from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Tuple
import uuid
import zipfile
from PIL import Image, ImageDraw

from builder.apps import APPS, KeySpec
from builder.icons import COLORS, FONT_BOLD, S, draw_centered_text, font, render_icon, tint
from builder.keycodes import EMPTY_HOTKEY, parse_combo

ROOT = Path(__file__).resolve().parent
PLUGIN_DIR = ROOT / "plugin"
DIST_DIR = ROOT / "dist"
ASSETS_DIR = ROOT / "assets"

PLUGIN_UUID = "io.github.prgrow.workspacedeck"
PLUGIN_VERSION = "1.0.3.0"
APP_ORDER = ["sheets", "docs", "slides", "gmail", "calendar", "drive", "meet"]

DEVICES = {
    "xl":   {"name": "XL",   "full_name": "Stream Deck XL",           "model": "20GAT9901", "type": 2, "cols": 8, "rows": 4},
    "mk2":  {"name": "MK2",  "full_name": "Stream Deck MK.2",         "model": "20GBA9901", "type": 0, "cols": 5, "rows": 3},
    "plus": {"name": "Plus", "full_name": "Stream Deck +",            "model": "20GBD9901", "type": 7, "cols": 4, "rows": 2},
    "neo":  {"name": "Neo",  "full_name": "Stream Deck Neo",          "model": "20GBJ9901", "type": 9, "cols": 4, "rows": 2},
    "mini": {"name": "Mini", "full_name": "Stream Deck Mini",         "model": "20GAI9901", "type": 1, "cols": 3, "rows": 2},
}

OS_TARGETS = {
    "windows": "Windows",
    "macos": "macOS",
}

NAMESPACE_UUID = uuid.UUID("3d1b9c6e-82f4-4c59-a710-2e6f9d50b812")
SD_V2_ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTVW"


def det_uuid(seed: str) -> str:
    return str(uuid.uuid5(NAMESPACE_UUID, seed)).lower()


def sd_v2_folder_id(uuid_str: str) -> str:
    """Encode a UUID into Stream Deck v2.0 Base32 subfolder ID (26 chars + 'Z')."""
    raw = uuid.UUID(uuid_str).bytes
    val = int.from_bytes(raw, "big") << 2
    return "".join(SD_V2_ALPHABET[(val >> (5 * (25 - i))) & 31] for i in range(26)) + "Z"


# ---------------------------------------------------------------------------
# 1. Plugin & Action Icons
# ---------------------------------------------------------------------------
def _make_plugin_icon(size: int) -> Image.Image:
    """Render dark-glass WorkspaceDeck emblem (4-color Workspace tiles + auto-switch ring)."""
    sc = 4
    w = size * sc
    img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Outer dark-glass card border
    pad = int(w * 0.04)
    rad = int(w * 0.16)
    d.rounded_rectangle([pad, pad, w - pad, w - pad], radius=rad, fill=(18, 24, 32, 255), outline=(44, 62, 80, 255), width=max(2, w // 48))

    # 2x2 Google Workspace colored tiles inside
    colors = [
        (34, 197, 94, 255),   # Sheets green
        (59, 130, 246, 255),  # Docs blue
        (245, 158, 11, 255),  # Slides amber
        (239, 68, 68, 255),   # Gmail red
    ]
    tile = int(w * 0.28)
    gap = int(w * 0.06)
    start = (w - (tile * 2 + gap)) // 2
    t_rad = int(tile * 0.24)
    for idx, col in enumerate(colors):
        cx = start + (idx % 2) * (tile + gap)
        cy = start + (idx // 2) * (tile + gap)
        d.rounded_rectangle([cx, cy, cx + tile, cy + tile], radius=t_rad, fill=tint(col[:3], 0.30, (16, 22, 28)), outline=col, width=max(2, w // 36))

    # Center lightning bolt / auto-switch badge
    cx, cy = w // 2, w // 2
    br = int(w * 0.15)
    d.ellipse([cx - br, cy - br, cx + br, cy + br], fill=(12, 16, 22, 255), outline=(52, 211, 153, 255), width=max(2, w // 42))
    bolt = [
        (cx + int(br * 0.12), cy - int(br * 0.62)),
        (cx - int(br * 0.42), cy + int(br * 0.06)),
        (cx + int(br * 0.02), cy + int(br * 0.06)),
        (cx - int(br * 0.14), cy + int(br * 0.62)),
        (cx + int(br * 0.44), cy - int(br * 0.08)),
        (cx - int(br * 0.02), cy - int(br * 0.08)),
    ]
    d.polygon(bolt, fill=(52, 211, 153, 255))

    return img.resize((size, size), Image.Resampling.LANCZOS)


def _make_mono_icon(size: int, kind: str) -> Image.Image:
    """Render pure white (#FFFFFF) monochrome sidebar icons (Marketplace compliant)."""
    sc = 4
    w = size * sc
    img = Image.new("RGBA", (w, w), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fg = (255, 255, 255, 255)
    sw = max(2, w // 12)

    if kind == "category":
        pad = int(w * 0.14)
        gap = int(w * 0.10)
        cell = (w - 2 * pad - gap) // 2
        r = max(2, cell // 4)
        for ix in range(2):
            for iy in range(2):
                x0 = pad + ix * (cell + gap)
                y0 = pad + iy * (cell + gap)
                if ix == 1 and iy == 1:
                    d.rounded_rectangle([x0, y0, x0 + cell, y0 + cell], radius=r, fill=fg)
                else:
                    d.rounded_rectangle([x0, y0, x0 + cell, y0 + cell], radius=r, outline=fg, width=sw)
    elif kind == "auto":
        cx, cy = w // 2, w // 2
        r = int(w * 0.34)
        d.arc([cx - r, cy - r, cx + r, cy + r], start=35, end=215, fill=fg, width=sw)
        d.arc([cx - r, cy - r, cx + r, cy + r], start=215, end=395, fill=fg, width=sw)
        br = int(w * 0.16)
        d.ellipse([cx - br, cy - br, cx + br, cy + br], fill=fg)
    else:  # jump
        pad = int(w * 0.16)
        d.rounded_rectangle([pad, pad, w - pad, w - pad], radius=max(2, w // 6), outline=fg, width=sw)
        mid = w // 2
        d.line([(int(w * 0.30), mid), (int(w * 0.68), mid)], fill=fg, width=sw)
        d.polygon([
            (int(w * 0.74), mid),
            (int(w * 0.54), int(w * 0.32)),
            (int(w * 0.54), int(w * 0.68)),
        ], fill=fg)

    return img.resize((size, size), Image.Resampling.LANCZOS)


def generate_plugin_icons() -> None:
    imgs_dir = PLUGIN_DIR / "imgs"
    imgs_dir.mkdir(parents=True, exist_ok=True)

    _make_plugin_icon(256).save(imgs_dir / "plugin-icon.png", optimize=True)
    _make_plugin_icon(512).save(imgs_dir / "plugin-icon@2x.png", optimize=True)

    _make_mono_icon(28, "category").save(imgs_dir / "category.png", optimize=True)
    _make_mono_icon(56, "category").save(imgs_dir / "category@2x.png", optimize=True)

    _make_mono_icon(20, "auto").save(imgs_dir / "action-auto.png", optimize=True)
    _make_mono_icon(40, "auto").save(imgs_dir / "action-auto@2x.png", optimize=True)

    _make_mono_icon(20, "jump").save(imgs_dir / "action-jump.png", optimize=True)
    _make_mono_icon(40, "jump").save(imgs_dir / "action-jump@2x.png", optimize=True)

    key_auto = render_icon("Auto-Switch", "refresh", "sheets")
    key_auto.resize((72, 72), Image.Resampling.LANCZOS).save(imgs_dir / "key-auto.png", optimize=True)
    key_auto.save(imgs_dir / "key-auto@2x.png", optimize=True)

    key_jump = render_icon("Workspace", "grid_view", "hub")
    key_jump.resize((72, 72), Image.Resampling.LANCZOS).save(imgs_dir / "key-jump.png", optimize=True)
    key_jump.save(imgs_dir / "key-jump@2x.png", optimize=True)


# ---------------------------------------------------------------------------
# 2. Unified Multi-Page Stream Deck v2.0 Profile Builder
# ---------------------------------------------------------------------------
def build_action_json(
    spec: KeySpec,
    img_name: Optional[str],
    os_name: str,
    seed: str,
    *,
    app_id: str,
    local_page_idx: int,
    num_app_pages: int,
) -> dict:
    aid = det_uuid(f"action:{seed}")
    state = {
        "FontFamily": "",
        "FontSize": 10,
        "FontStyle": "",
        "FontUnderline": False,
        "OutlineThickness": 2,
        "ShowTitle": False,
        "Title": spec.label,
        "TitleAlignment": "bottom",
        "TitleColor": "#ffffff",
    }
    if img_name:
        state["Image"] = f"Images/{img_name}"
    act = spec.action
    t = act["type"]

    if t == "auto_switch":
        # IMPORTANT: Omit "Image" so Stream Deck allows dynamic setImage() live status updates!
        live_state = {
            "FontFamily": "",
            "FontSize": 10,
            "FontStyle": "",
            "FontUnderline": False,
            "OutlineThickness": 2,
            "ShowTitle": False,
            "Title": "",
            "TitleAlignment": "bottom",
            "TitleColor": "#ffffff",
        }
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": "Auto-Switch Toggle",
            "Plugin": {"Name": "WorkspaceDeck", "UUID": PLUGIN_UUID, "Version": PLUGIN_VERSION},
            "Resources": None,
            "Settings": {},
            "State": 0,
            "States": [live_state],
            "UUID": f"{PLUGIN_UUID}.auto-switch",
        }

    if t == "page":
        # Intra-app page jump via WorkspaceDeck app-tab so pages stay scoped to the active Workspace app!
        delta = 1 if act["dir"] == "next" else -1
        target_offset = (local_page_idx + delta) % num_app_pages
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "WorkspaceDeck", "UUID": PLUGIN_UUID, "Version": PLUGIN_VERSION},
            "Resources": None,
            "Settings": {
                "target_app": app_id,
                "page_offset": target_offset,
                "keep_static_icon": True,
            },
            "State": 0,
            "States": [state],
            "UUID": f"{PLUGIN_UUID}.app-tab",
        }

    if t == "hotkey":
        combo = act["win"] if os_name == "windows" else act["mac"]
        hk_obj = parse_combo(combo, os_name)
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "Activate a Key Command", "UUID": "com.elgato.streamdeck.system.hotkey", "Version": "1.0"},
            "Resources": None,
            "Settings": {"Coalesce": True, "Hotkeys": [hk_obj, EMPTY_HOTKEY, EMPTY_HOTKEY, EMPTY_HOTKEY]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.hotkey",
        }

    if t == "website":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "Website", "UUID": "com.elgato.streamdeck.system.website", "Version": "1.0"},
            "Resources": None,
            "Settings": {"openInBrowser": True, "path": act["url"]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.website",
        }

    if t == "text":
        return {
            "ActionID": aid,
            "LinkedTitle": True,
            "Name": spec.label,
            "Plugin": {"Name": "Text", "UUID": "com.elgato.streamdeck.system.text", "Version": "1.0"},
            "Resources": None,
            "Settings": {"isSendingEnter": False, "pastedText": act["text"]},
            "State": 0,
            "States": [state],
            "UUID": "com.elgato.streamdeck.system.text",
        }

    raise ValueError(f"Unsupported action type: {t}")


AUTO_SWITCH_SPEC = KeySpec("ws_auto_switch", "Auto-Switch", "refresh", "sheets", {"type": "auto_switch"})


def _inject_auto_switch_key(specs: List[KeySpec], device_id: str, is_last_app_page: bool) -> List[KeySpec]:
    """Place the live Auto-Switch Status/Toggle key on the last page of every Workspace app."""
    if not is_last_app_page:
        return list(specs)
    out = list(specs)
    # On MK.2 Page 3, slots 13 & 14 are Prev/Next page buttons, so place Auto-Switch at slot 12.
    # On XL, Plus, Neo, Mini, the final slot is the page nav button, so place Auto-Switch right before it (slots - 2).
    target_idx = len(out) - 3 if device_id == "mk2" else len(out) - 2
    out[target_idx] = AUTO_SWITCH_SPEC
    return out


def build_unified_profile(
    device_id: str,
    os_name: str,
    profiles_dir: Path,
    icon_cache: Dict[Tuple[str, str, str], bytes],
) -> Tuple[Path, Dict[str, int], int]:
    dev = DEVICES[device_id]
    os_label = OS_TARGETS[os_name]
    cols, rows = dev["cols"], dev["rows"]
    slots = cols * rows

    profile_name = f"WorkspaceDeck {dev['name']} ({os_label})"
    out_path = profiles_dir / f"{profile_name}.streamDeckProfile"

    # Flatten all 7 Workspace apps into sequential pages and record each app's 0-based landing page index
    all_pages: List[Tuple[str, int, int, str, List[KeySpec]]] = []
    app_page_map: Dict[str, int] = {}

    for app_id in APP_ORDER:
        app = APPS[app_id]
        app_pages = app["layouts"][device_id]
        app_page_map[app_id] = len(all_pages)
        num_app_pages = len(app_pages)
        for local_idx, (page_title, specs) in enumerate(app_pages):
            if len(specs) != slots:
                raise ValueError(f"{app_id}/{device_id} page {local_idx} has {len(specs)} keys, expected {slots}")
            patched_specs = _inject_auto_switch_key(specs, device_id, is_last_app_page=(local_idx == num_app_pages - 1))
            full_page_name = f"{app['name']} — {page_title}"
            all_pages.append((app_id, local_idx, num_app_pages, full_page_name, patched_specs))

    seed_prefix = f"workspacedeck:{device_id}:{os_name}"
    profile_uuid = det_uuid(f"{seed_prefix}:profile")
    default_uuid = det_uuid(f"{seed_prefix}:default")
    page_uuids = [det_uuid(f"{seed_prefix}:page:{i}") for i in range(len(all_pages))]

    root_manifest = {
        "Device": {"Model": dev["model"], "UUID": ""},
        "InstalledByPluginUUID": PLUGIN_UUID,
        "Name": profile_name,
        "Pages": {
            "Current": page_uuids[0],
            "Default": default_uuid,
            "Pages": page_uuids,
        },
        "PreconfiguredName": profile_name,
        "Version": "2.0",
    }

    base = f"{profile_uuid}.sdProfile"
    profiles_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        def add_dir(p: str):
            if not p.endswith("/"):
                p += "/"
            zi = zipfile.ZipInfo(p)
            zi.external_attr = 0x10
            zf.writestr(zi, b"")

        add_dir(f"{base}/")
        zf.writestr(f"{base}/manifest.json", json.dumps(root_manifest, indent=2))
        add_dir(f"{base}/Profiles/")

        # Empty Default page folder (Stream Deck v2.0 requires this)
        def_folder = sd_v2_folder_id(default_uuid)
        add_dir(f"{base}/Profiles/{def_folder}/")
        zf.writestr(
            f"{base}/Profiles/{def_folder}/manifest.json",
            json.dumps({"Controllers": [{"Actions": None, "Type": "Keypad"}], "Icon": "", "Name": ""}, indent=2),
        )

        for global_idx, ((app_id, local_idx, num_app_pages, full_page_name, specs), p_uuid) in enumerate(
            zip(all_pages, page_uuids)
        ):
            p_folder = sd_v2_folder_id(p_uuid)
            add_dir(f"{base}/Profiles/{p_folder}/")
            add_dir(f"{base}/Profiles/{p_folder}/Images/")

            actions = {}
            for slot_idx, spec in enumerate(specs):
                col = slot_idx % cols
                row = slot_idx // cols
                if spec.action["type"] == "auto_switch":
                    actions[f"{col},{row}"] = build_action_json(
                        spec,
                        None,
                        os_name,
                        f"{seed_prefix}:p{global_idx}:{col},{row}",
                        app_id=app_id,
                        local_page_idx=local_idx,
                        num_app_pages=num_app_pages,
                    )
                else:
                    cache_key = (spec.label, spec.glyph, spec.cat)
                    if cache_key not in icon_cache:
                        icon_img = render_icon(spec.label, spec.glyph, spec.cat)
                        buf = BytesIO()
                        icon_img.save(buf, format="PNG", optimize=True)
                        icon_cache[cache_key] = buf.getvalue()

                    img_name = f"p{global_idx}_{col}_{row}.png"
                    zf.writestr(f"{base}/Profiles/{p_folder}/Images/{img_name}", icon_cache[cache_key])
                    actions[f"{col},{row}"] = build_action_json(
                        spec,
                        img_name,
                        os_name,
                        f"{seed_prefix}:p{global_idx}:{col},{row}",
                        app_id=app_id,
                        local_page_idx=local_idx,
                        num_app_pages=num_app_pages,
                    )

            page_manifest = {
                "Controllers": [{"Actions": actions, "Type": "Keypad"}],
                "Icon": "",
                "Name": full_page_name,
            }
            zf.writestr(f"{base}/Profiles/{p_folder}/manifest.json", json.dumps(page_manifest, indent=2))

    return out_path, app_page_map, len(all_pages)


# ---------------------------------------------------------------------------
# 3. Compile Native Windows Watcher (csc.exe)
# ---------------------------------------------------------------------------
def compile_win_watcher() -> None:
    src = ROOT / "src" / "WinWatcher.cs"
    out = PLUGIN_DIR / "bin" / "win-watcher.exe"
    if os.name != "nt":
        if not out.exists():
            print("WARNING: Not running on Windows and plugin/bin/win-watcher.exe is missing.")
        return

    csc_candidates = [
        Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"),
        Path(r"C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"),
    ]
    csc = next((p for p in csc_candidates if p.exists()), None)
    if csc is None:
        if out.exists():
            print("INFO: csc.exe not found; reusing existing plugin/bin/win-watcher.exe")
            return
        raise RuntimeError("csc.exe not found; cannot compile src/WinWatcher.cs")

    cmd = [
        str(csc),
        "/nologo",
        "/target:exe",
        "/optimize+",
        "/r:System.dll",
        "/r:System.Windows.Forms.dll",
        f"/out:{out}",
        str(src),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"csc.exe failed:\n{res.stdout}\n{res.stderr}")
    print(f"Compiled {out.relative_to(ROOT)} ({out.stat().st_size:,} bytes)")


# ---------------------------------------------------------------------------
# 4. Package .streamDeckPlugin Archive
# ---------------------------------------------------------------------------
def package_plugin() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_zip = DIST_DIR / "WorkspaceDeck.streamDeckPlugin"
    root_folder = f"{PLUGIN_UUID}.sdPlugin"

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        def add_dir(rel: str):
            arc = f"{root_folder}/{rel}".rstrip("/") + "/"
            zi = zipfile.ZipInfo(arc)
            zi.external_attr = 0x10
            zf.writestr(zi, b"")

        zi_root = zipfile.ZipInfo(f"{root_folder}/")
        zi_root.external_attr = 0x10
        zf.writestr(zi_root, b"")

        dirs_added = set()
        for item in sorted(PLUGIN_DIR.rglob("*")):
            if item.name.startswith(".") or "__pycache__" in item.parts:
                continue
            rel = item.relative_to(PLUGIN_DIR).as_posix()
            if item.is_dir():
                if rel not in dirs_added:
                    add_dir(rel)
                    dirs_added.add(rel)
            else:
                parent_rel = item.parent.relative_to(PLUGIN_DIR).as_posix()
                if parent_rel != "." and parent_rel not in dirs_added:
                    add_dir(parent_rel)
                    dirs_added.add(parent_rel)
                zf.write(item, f"{root_folder}/{rel}")

    return out_zip


# ---------------------------------------------------------------------------
# 5. README Hero Banner Graphic
# ---------------------------------------------------------------------------
def render_hero_banner() -> Path:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    w, h = 1280, 440
    img = Image.new("RGBA", (w, h), (10, 14, 19, 255))
    d = ImageDraw.Draw(img)

    # Subtle top gradient glow bar
    d.rounded_rectangle([24, 24, w - 24, h - 24], radius=24, fill=(15, 21, 29, 255), outline=(36, 50, 66, 255), width=2)

    # Left: Plugin Emblem
    emblem = _make_plugin_icon(140)
    img.paste(emblem, (64, 62), emblem)

    # Header typography
    f_title = font(FONT_BOLD, 12.5)
    f_sub = font(FONT_BOLD, 5.2)
    f_pill = font(FONT_BOLD, 4.0)
    f_sm = font(FONT_BOLD, 3.6)

    d.text((232, 68), "WorkspaceDeck", font=f_title, fill=(244, 248, 252, 255))
    d.text((234, 132), "Auto-Switching Google Workspace Plugin for Elgato Stream Deck", font=f_sub, fill=(148, 163, 184, 255))

    # Feature pills
    pills = [
        ("Zero Extensions", (34, 197, 94)),
        ("100% Local", (59, 130, 246)),
        ("7 Workspace Apps", (245, 158, 11)),
        ("Win & macOS", (20, 184, 166)),
        ("5 Stream Decks", (168, 85, 247)),
    ]
    px = 234
    py = 172
    for text, col in pills:
        bb = d.textbbox((0, 0), text, font=f_pill)
        pw = (bb[2] - bb[0]) + 28
        ph = 32
        d.rounded_rectangle([px, py, px + pw, py + ph], radius=16, fill=tint(col, 0.20, (16, 22, 28)), outline=col, width=2)
        draw_centered_text(d, text, px + pw / 2, py + ph / 2, f_pill, (236, 244, 250, 255))
        px += pw + 12

    # Bottom: 7-App Auto-Switch Strip
    app_cards = [
        ("Sheets",   "sheets",   "2 Pages"),
        ("Docs",     "docs",     "2 Pages"),
        ("Slides",   "slides",   "2 Pages"),
        ("Gmail",    "gmail",    "2 Pages"),
        ("Calendar", "cal",      "2 Pages"),
        ("Drive",    "drive",    "2 Pages"),
        ("Meet",     "meet",     "2 Pages"),
    ]
    card_w = 152
    card_h = 128
    gap = 16
    start_x = (w - (7 * card_w + 6 * gap)) // 2
    card_y = 252

    for i, (label, ckey, sub) in enumerate(app_cards):
        x0 = start_x + i * (card_w + gap)
        col = COLORS[ckey]
        d.rounded_rectangle([x0, card_y, x0 + card_w, card_y + card_h], radius=16, fill=(19, 26, 35, 255), outline=col, width=2)
        d.rounded_rectangle([x0 + 40, card_y + 10, x0 + card_w - 40, card_y + 15], radius=3, fill=col)
        draw_centered_text(d, label, x0 + card_w / 2, card_y + 56, f_sub, (244, 248, 252, 255))
        d.rounded_rectangle([x0 + 30, card_y + 84, x0 + card_w - 30, card_y + 110], radius=12, fill=tint(col, 0.22, (16, 22, 28)))
        draw_centered_text(d, sub, x0 + card_w / 2, card_y + 97, f_sm, col + (255,))

    out = ASSETS_DIR / "workspacedeck-banner.png"
    img.save(out, optimize=True)
    return out


def main() -> int:
    print("1/5 Generating plugin & action icons...")
    generate_plugin_icons()

    print("2/5 Building 10 unified multi-page Stream Deck v2.0 profiles...")
    profiles_dir = PLUGIN_DIR / "profiles"
    if profiles_dir.exists():
        shutil.rmtree(profiles_dir)
    profiles_dir.mkdir(parents=True, exist_ok=True)

    icon_cache: Dict[Tuple[str, str, str], bytes] = {}
    page_map: Dict[str, Dict[str, int]] = {}

    for os_name in ("windows", "macos"):
        for dev_id in ("xl", "mk2", "plus", "neo", "mini"):
            out_path, dev_page_map, total_pages = build_unified_profile(dev_id, os_name, profiles_dir, icon_cache)
            page_map[dev_id] = dev_page_map
            print(f"    {out_path.name} ({total_pages} pages, {out_path.stat().st_size:,} bytes)")

    page_map_path = PLUGIN_DIR / "bin" / "page-map.json"
    page_map_path.write_text(json.dumps(page_map, indent=2) + "\n", encoding="utf-8")
    print(f"    Wrote {page_map_path.relative_to(ROOT)} ({len(icon_cache)} unique cached icons)")

    print("3/5 Compiling native Windows foreground window watcher...")
    if "--skip-compile" not in sys.argv:
        compile_win_watcher()

    print("4/5 Packaging dist/WorkspaceDeck.streamDeckPlugin...")
    pkg = package_plugin()
    print(f"    Built {pkg.relative_to(ROOT)} ({pkg.stat().st_size:,} bytes)")

    print("5/5 Rendering README hero banner...")
    banner = render_hero_banner()
    print(f"    Rendered {banner.relative_to(ROOT)}")

    print("\nBuild complete!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
