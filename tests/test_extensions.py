"""Validate custom Hermes WebUI extension bundles, manifests, and styles."""

import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXT_DIR = REPO / "extensions"


def test_all_extensions_have_valid_manifests_and_assets():
    expected = {"rohini-focus", "emoji-picker", "mcq-interactive", "multi-slash"}
    found = {p.name for p in EXT_DIR.iterdir() if p.is_dir()}
    assert expected.issubset(found)

    for ext_name in sorted(expected):
        base = EXT_DIR / ext_name
        manifest = json.loads((base / "manifest.json").read_text(encoding="utf-8"))
        ext_meta = json.loads((base / "extension.json").read_text(encoding="utf-8"))
        assert ext_meta["id"] == ext_name
        assert manifest["extensions"][0]["id"] == ext_name
        for rel in manifest["extensions"][0].get("scripts", []):
            asset = base / rel
            assert asset.is_file(), f"Missing script: {asset}"
            # Quick Node syntax check if node is installed
        for rel in manifest["extensions"][0].get("stylesheets", []):
            asset = base / rel
            assert asset.is_file(), f"Missing stylesheet: {asset}"


def test_rohini_css_specificity_for_light_and_dark():
    css = (EXT_DIR / "rohini-focus" / "assets" / "rohini-focus.css").read_text(encoding="utf-8")
    assert ':root[data-skin="rohini"]:not(.dark)' in css
    assert ':root.dark[data-skin="rohini"]' in css
    assert "--bg:#F6F2E8" in css
    assert "--bg:#151412" in css
    assert "--accent:#A86814" in css
    assert "--accent:#CFA052" in css
    assert ':root[data-skin="rohini"] .empty-logo::before{display:none!important;}' in css


def test_js_syntax_valid_with_node_if_available():
    node = subprocess.run(["which", "node"], capture_output=True, text=True)
    if node.returncode != 0:
        return
    for js_file in EXT_DIR.rglob("*.js"):
        chk = subprocess.run(["node", "--check", str(js_file)], capture_output=True, text=True)
        assert chk.returncode == 0, f"Syntax error in {js_file}: {chk.stderr}"
