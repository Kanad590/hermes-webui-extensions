#!/usr/bin/env python3
"""Install or update Kanad590's custom Hermes WebUI extensions into ~/.hermes/webui/extensions/."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXTENSIONS_SRC = REPO_ROOT / "extensions"
WEBUI_STATE_DIR = Path.home() / ".hermes" / "webui"
EXTENSIONS_DEST = WEBUI_STATE_DIR / "extensions"
INSTALL_MANIFEST_PATH = WEBUI_STATE_DIR / "extension-install-manifest.json"


def _collect_rel_files(ext_dir: Path) -> list[str]:
    return sorted(
        p.relative_to(ext_dir).as_posix()
        for p in ext_dir.rglob("*")
        if p.is_file()
    )


def install_all() -> list[str]:
    EXTENSIONS_DEST.mkdir(parents=True, exist_ok=True)
    if INSTALL_MANIFEST_PATH.exists():
        manifest_data = json.loads(INSTALL_MANIFEST_PATH.read_text(encoding="utf-8"))
    else:
        manifest_data = {"version": 1, "installed": {}}
    installed_map = manifest_data.setdefault("installed", {})

    installed_ids: list[str] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    for src_dir in sorted(EXTENSIONS_SRC.iterdir()):
        if not src_dir.is_dir():
            continue
        ext_meta = json.loads((src_dir / "extension.json").read_text(encoding="utf-8"))
        ext_id = ext_meta["id"]
        dest_dir = EXTENSIONS_DEST / ext_id
        if dest_dir.exists():
            shutil.rmtree(dest_dir)
        shutil.copytree(src_dir, dest_dir)
        installed_map[ext_id] = {
            "version": ext_meta["version"],
            "files": _collect_rel_files(dest_dir),
            "installed_at": now_iso,
        }
        installed_ids.append(ext_id)

    payload = json.dumps(manifest_data, ensure_ascii=False, indent=2) + "\n"
    fd, tmp_path = tempfile.mkstemp(prefix=".ext-manifest-", dir=str(WEBUI_STATE_DIR))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        os.replace(tmp_path, INSTALL_MANIFEST_PATH)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise

    return installed_ids


if __name__ == "__main__":
    ids = install_all()
    print("Installed/updated extensions:", ", ".join(ids))
    print("Target:", EXTENSIONS_DEST)
    print("Restart hermes-webui.service (if needed) or reload the browser tab.")
