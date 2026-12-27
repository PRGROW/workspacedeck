"""End-to-end validation suite for the built WorkspaceDeck.streamDeckPlugin archive."""

from io import BytesIO
import json
from pathlib import Path
import unittest
import zipfile
from PIL import Image

from build_plugin import APP_ORDER, DEVICES, PLUGIN_UUID, sd_v2_folder_id

ROOT = Path(__file__).resolve().parent.parent
PKG_PATH = ROOT / "dist" / "WorkspaceDeck.streamDeckPlugin"
PREFIX = f"{PLUGIN_UUID}.sdPlugin/"

EXPECTED_PAGES = {
    "xl": 14,
    "mk2": 21,
    "plus": 28,
    "neo": 28,
    "mini": 28,
}

APP_PREFIXES = {
    "sheets": "Google Sheets",
    "docs": "Google Docs",
    "slides": "Google Slides",
    "gmail": "Gmail",
    "calendar": "Google Calendar",
    "drive": "Google Drive",
    "meet": "Google Meet",
}


class TestWorkspaceDeckPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert PKG_PATH.exists(), f"Missing built package: {PKG_PATH}"
        cls.zf = zipfile.ZipFile(PKG_PATH, "r")
        cls.names = set(cls.zf.namelist())
        cls.manifest = json.loads(cls.zf.read(f"{PREFIX}manifest.json").decode("utf-8"))
        cls.page_map = json.loads(cls.zf.read(f"{PREFIX}bin/page-map.json").decode("utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.zf.close()

    def test_archive_integrity(self):
        self.assertIsNone(self.zf.testzip())

    def test_manifest_and_core_files(self):
        m = self.manifest
        self.assertEqual(m["UUID"], PLUGIN_UUID)
        self.assertEqual(m["SDKVersion"], 3)
        self.assertEqual(m["Nodejs"]["Version"], "24")
        self.assertEqual(m["CodePath"], "bin/plugin.mjs")
        self.assertEqual(m["PropertyInspectorPath"], "ui/pi.html")
        self.assertEqual(len(m["Actions"]), 2)
        self.assertEqual(len(m["Profiles"]), 10)

        for rel in [
            "bin/plugin.mjs",
            "bin/matcher.mjs",
            "bin/icons.mjs",
            "bin/page-map.json",
            "bin/win-watcher.exe",
            "ui/pi.html",
            "ui/pi.js",
        ]:
            self.assertIn(f"{PREFIX}{rel}", self.names, f"Missing {rel}")

        # Verify win-watcher.exe has valid Windows PE header
        exe_bytes = self.zf.read(f"{PREFIX}bin/win-watcher.exe")
        self.assertGreater(len(exe_bytes), 2048)
        self.assertEqual(exe_bytes[:2], b"MZ")

    def test_all_manifest_icons_exist_1x_and_2x(self):
        m = self.manifest
        icon_bases = [m["Icon"], m["CategoryIcon"]]
        for act in m["Actions"]:
            icon_bases.append(act["Icon"])
            for st in act["States"]:
                icon_bases.append(st["Image"])

        for base in icon_bases:
            for suffix in (".png", "@2x.png"):
                arc = f"{PREFIX}{base}{suffix}"
                self.assertIn(arc, self.names, f"Missing icon {arc}")
                img = Image.open(BytesIO(self.zf.read(arc)))
                self.assertGreater(img.width, 0)
                self.assertGreater(img.height, 0)

    def test_all_10_bundled_profiles_and_page_maps(self):
        for prof_entry in self.manifest["Profiles"]:
            prof_rel = f"{prof_entry['Name']}.streamDeckProfile"
            arc = f"{PREFIX}{prof_rel}"
            self.assertIn(arc, self.names, f"Missing bundled profile {arc}")

            dev_id = next(k for k, v in DEVICES.items() if v["type"] == prof_entry["DeviceType"])
            is_mac = "(macOS)" in prof_entry["Name"]
            expected_count = EXPECTED_PAGES[dev_id]
            pages_per_app = expected_count // len(APP_ORDER)

            prof_bytes = self.zf.read(arc)
            with zipfile.ZipFile(BytesIO(prof_bytes), "r") as pz:
                self.assertIsNone(pz.testzip())
                pnames = set(pz.namelist())
                root_manifests = [n for n in pnames if n.endswith(".sdProfile/manifest.json")]
                self.assertEqual(len(root_manifests), 1)
                root_path = root_manifests[0]
                sd_root = root_path[: -len("manifest.json")]
                rm = json.loads(pz.read(root_path).decode("utf-8"))

                self.assertEqual(rm["Version"], "2.0")
                self.assertEqual(rm["InstalledByPluginUUID"], PLUGIN_UUID)
                self.assertEqual(rm["Device"]["Model"], DEVICES[dev_id]["model"])

                page_uuids = rm["Pages"]["Pages"]
                self.assertEqual(len(page_uuids), expected_count)

                # Default folder exists
                def_folder = sd_v2_folder_id(rm["Pages"]["Default"])
                self.assertIn(f"{sd_root}Profiles/{def_folder}/manifest.json", pnames)

                # Validate page-map alignment and every single page's actions & images
                auto_switch_apps = set()
                for idx, puuid in enumerate(page_uuids):
                    pfolder = sd_v2_folder_id(puuid)
                    p_manifest_path = f"{sd_root}Profiles/{pfolder}/manifest.json"
                    self.assertIn(p_manifest_path, pnames)
                    pm = json.loads(pz.read(p_manifest_path).decode("utf-8"))

                    app_id = APP_ORDER[idx // pages_per_app]
                    local_idx = idx % pages_per_app
                    if local_idx == 0:
                        self.assertEqual(self.page_map[dev_id][app_id], idx)
                    self.assertTrue(
                        pm["Name"].startswith(APP_PREFIXES[app_id]),
                        f"Page {idx} ({pm['Name']}) does not start with {APP_PREFIXES[app_id]}",
                    )

                    actions = pm["Controllers"][0]["Actions"]
                    self.assertEqual(len(actions), DEVICES[dev_id]["cols"] * DEVICES[dev_id]["rows"])

                    for coord, act in actions.items():
                        st0 = act["States"][0]
                        if act["UUID"] == f"{PLUGIN_UUID}.auto-switch":
                            self.assertNotIn("Image", st0, f"Live auto-switch in {prof_rel} must not set State.Image")
                            auto_switch_apps.add(app_id)
                        else:
                            img_rel = st0["Image"]
                            img_arc = f"{sd_root}Profiles/{pfolder}/{img_rel}"
                            self.assertIn(img_arc, pnames, f"Missing image {img_arc}")
                            if idx == 0 and coord == "0,0":
                                im = Image.open(BytesIO(pz.read(img_arc)))
                                self.assertEqual(im.size, (144, 144))

                            if act["UUID"] == f"{PLUGIN_UUID}.app-tab":
                                s = act["Settings"]
                                self.assertEqual(s["target_app"], app_id)
                                self.assertTrue(s["keep_static_icon"])
                                self.assertIn(s["page_offset"], range(pages_per_app))
                            elif act["UUID"] == "com.elgato.streamdeck.system.hotkey":
                                hk = act["Settings"]["Hotkeys"][0]
                                if not is_mac:
                                    self.assertGreater(hk["VKeyCode"], 0, f"Invalid Win hotkey on {prof_rel} {coord}")
                                self.assertGreater(hk["QTKeyCode"], 0, f"Invalid QTKeyCode on {prof_rel} {coord}")

                self.assertEqual(auto_switch_apps, set(APP_ORDER), f"Missing auto-switch key for some app in {prof_rel}")


if __name__ == "__main__":
    unittest.main()
