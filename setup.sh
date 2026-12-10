#!/usr/bin/env bash
set -euo pipefail

# One-line installer for ANY Hermes WebUI instance:
#   curl -sSL https://kanad590.github.io/hermes-webui-extensions/setup.sh | bash
#
# Installs all 4 extensions from Kanad590's GitHub Pages registry (with SHA-256 verification)
# AND optionally enables Kanad590's gallery inside ~/Ai/hermes-webui (if present).

REGISTRY_URL="https://kanad590.github.io/hermes-webui-extensions/registry.json"
EXT_ROOT="${HERMES_WEBUI_EXTENSION_DIR:-$HOME/.hermes/webui/extensions}"
STATE_DIR="$HOME/.hermes/webui"
MANIFEST_PATH="$STATE_DIR/extension-install-manifest.json"
WEBUI_REPO="${HERMES_WEBUI_DIR:-$HOME/Ai/hermes-webui}"

python3 - "$REGISTRY_URL" "$EXT_ROOT" "$MANIFEST_PATH" <<'PY'
import hashlib, io, json, os, sys, tempfile, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path

reg_url, ext_root_str, manifest_str = sys.argv[1:4]
ext_root = Path(ext_root_str)
manifest_path = Path(manifest_str)
ext_root.mkdir(parents=True, exist_ok=True)
manifest_path.parent.mkdir(parents=True, exist_ok=True)

reg = json.loads(urllib.request.urlopen(reg_url, timeout=20).read().decode("utf-8"))
if manifest_path.exists():
    install_data = json.loads(manifest_path.read_text(encoding="utf-8"))
else:
    install_data = {"version": 1, "installed": {}}
installed = install_data.setdefault("installed", {})
now_iso = datetime.now(timezone.utc).isoformat()

for entry in reg.get("extensions", []):
    ext_id = entry["id"]
    raw = urllib.request.urlopen(entry["download"], timeout=30).read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != entry["sha256"]:
        raise RuntimeError(f"SHA-256 mismatch for {ext_id}: {digest} != {entry['sha256']}")
    zf = zipfile.ZipFile(io.BytesIO(raw))
    dest = ext_root / ext_id
    prefix = ext_id + "/"
    rel_files = []
    for info in zf.infolist():
        if info.is_dir():
            continue
        rel = info.filename[len(prefix):] if info.filename.startswith(prefix) else info.filename
        if ".." in Path(rel).parts or rel.startswith("/"):
            raise RuntimeError(f"Unsafe zip member: {rel}")
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(zf.read(info.filename))
        rel_files.append(rel)
    installed[ext_id] = {
        "version": entry["version"],
        "files": sorted(rel_files),
        "installed_at": now_iso,
    }
    print(f"Installed {ext_id} v{entry['version']}")

fd, tmp = tempfile.mkstemp(prefix=".ext-m-", dir=str(manifest_path.parent))
with os.fdopen(fd, "w", encoding="utf-8") as fh:
    fh.write(json.dumps(install_data, indent=2, ensure_ascii=False) + "\n")
os.replace(tmp, manifest_path)
PY

if [ -f "$WEBUI_REPO/api/extensions.py" ]; then
  echo "Detected Hermes WebUI at $WEBUI_REPO; you can also run:"
  echo "  git clone https://github.com/Kanad590/hermes-webui-extensions /tmp/hwx && python3 /tmp/hwx/scripts/apply_core_patches.py --webui-dir $WEBUI_REPO"
fi

if systemctl --user is-active --quiet hermes-webui.service 2>/dev/null; then
  systemctl --user restart hermes-webui.service
  echo "Restarted hermes-webui.service"
fi
