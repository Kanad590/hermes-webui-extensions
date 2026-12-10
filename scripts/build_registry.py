#!/usr/bin/env python3
"""Package extensions/ into deterministic zip artifacts under artifacts/ and generate registry.json."""

from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXTENSIONS_DIR = REPO_ROOT / "extensions"
ARTIFACTS_DIR = REPO_ROOT / "artifacts"
REGISTRY_PATH = REPO_ROOT / "registry.json"
BASE_URL = "https://kanad590.github.io/hermes-webui-extensions"


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build() -> dict:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    # Remove stale zip artifacts before regenerating
    for old_zip in ARTIFACTS_DIR.glob("*.zip"):
        old_zip.unlink()

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    entries: list[dict] = []

    for ext_dir in sorted(EXTENSIONS_DIR.iterdir()):
        if not ext_dir.is_dir():
            continue
        meta = json.loads((ext_dir / "extension.json").read_text(encoding="utf-8"))
        ext_id = meta["id"]
        version = meta["version"]
        zip_name = f"{ext_id}-{version}.zip"
        zip_path = ARTIFACTS_DIR / zip_name

        files = sorted(p for p in ext_dir.rglob("*") if p.is_file())
        file_hashes = []

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for fp in files:
                rel = fp.relative_to(ext_dir).as_posix()
                raw = fp.read_bytes()
                file_hashes.append({"path": rel, "sha256": _sha256_bytes(raw)})
                info = zipfile.ZipInfo(f"{ext_id}/{rel}", date_time=(2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                zf.writestr(info, raw)

        zip_bytes = zip_path.read_bytes()
        entry = dict(meta)
        entry.update({
            "entry_path": f"extensions/{ext_id}/extension.json",
            "runtime_manifest_path": f"extensions/{ext_id}/manifest.json",
            "download": f"{BASE_URL}/artifacts/{zip_name}",
            "sha256": _sha256_bytes(zip_bytes),
            "artifact_size": len(zip_bytes),
            "published_at": now_iso,
            "file_count": len(file_hashes),
            "file_sha256": file_hashes,
        })
        entries.append(entry)

    registry = {
        "version": 1,
        "generated_at": now_iso,
        "extensions": entries,
    }
    REGISTRY_PATH.write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return registry


if __name__ == "__main__":
    reg = build()
    print(f"Built {len(reg['extensions'])} extension artifacts -> {REGISTRY_PATH}")
    for e in reg["extensions"]:
        print(f"  - {e['id']} v{e['version']}: {e['artifact_size']}B | sha256={e['sha256'][:16]}...")
