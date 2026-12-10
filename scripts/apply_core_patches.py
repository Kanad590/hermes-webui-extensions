#!/usr/bin/env python3
"""Apply remaining minimal core-only Hermes WebUI patches cleanly & idempotently after upstream updates.

Core-only items not suited for pure browser extensions:
1. Sarvam /v2/models endpoint recognition in api/config.py
2. @profile / recent-chat mentions (index.html, style.css, messages.js, README.md)
3. Inline assistant message feedback buttons (ui.js, style.css)
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PATCHES_DIR = REPO_ROOT / "patches"


def patch_custom_extension_registry(webui_dir: Path) -> bool:
    ext_py = webui_dir / "api" / "extensions.py"
    text = ext_py.read_text(encoding="utf-8")
    changed = False

    hosts_old = '_REGISTRY_ALLOWED_DOWNLOAD_HOSTS = frozenset({"hermes-webui.github.io"})'
    hosts_new = '_REGISTRY_ALLOWED_DOWNLOAD_HOSTS = frozenset({"hermes-webui.github.io", "kanad590.github.io"})'
    if hosts_old in text:
        text = text.replace(hosts_old, hosts_new, 1)
        changed = True
    elif '"kanad590.github.io"' not in text:
        print("[warn] Could not update _REGISTRY_ALLOWED_DOWNLOAD_HOSTS in api/extensions.py", file=sys.stderr)
        return False

    reg_old = (
        '            raw = opener.open(_REGISTRY_URL, timeout=10).read(2 * 1024 * 1024)\n'
        '            data = json.loads(raw.decode("utf-8"))\n'
        '            if isinstance(data, list):\n'
        '                entries = data\n'
        '            elif isinstance(data, dict):\n'
        '                entries = data.get("extensions") or data.get("entries") or []\n'
        '            else:\n'
        '                entries = []\n'
        '            if not isinstance(entries, list):\n'
        '                entries = []'
    )
    reg_new = (
        '            def _parse_reg(raw_bytes):\n'
        '                data = json.loads(raw_bytes.decode("utf-8"))\n'
        '                if isinstance(data, list):\n'
        '                    return data\n'
        '                if isinstance(data, dict):\n'
        '                    val = data.get("extensions") or data.get("entries") or []\n'
        '                    return val if isinstance(val, list) else []\n'
        '                return []\n'
        '            official_entries = _parse_reg(opener.open(_REGISTRY_URL, timeout=10).read(2 * 1024 * 1024))\n'
        '            extra_urls = ["https://kanad590.github.io/hermes-webui-extensions/registry.json"]\n'
        '            env_extra = os.environ.get("HERMES_WEBUI_EXTRA_REGISTRIES", "").strip()\n'
        '            if env_extra:\n'
        '                extra_urls.extend([u.strip() for u in env_extra.split(",") if u.strip()])\n'
        '            extra_entries = []\n'
        '            for extra_url in extra_urls:\n'
        '                try:\n'
        '                    extra_entries.extend(_parse_reg(opener.open(extra_url, timeout=8).read(2 * 1024 * 1024)))\n'
        '                except Exception:\n'
        '                    pass\n'
        '            seen_ids = set()\n'
        '            entries = []\n'
        '            for item in extra_entries + official_entries:\n'
        '                if isinstance(item, dict) and item.get("id") and item["id"] not in seen_ids:\n'
        '                    seen_ids.add(item["id"])\n'
        '                    entries.append(item)'
    )
    if "kanad590.github.io/hermes-webui-extensions/registry.json" not in text:
        if reg_old not in text:
            print("[warn] Could not patch get_extension_registry() in api/extensions.py", file=sys.stderr)
            return False
        text = text.replace(reg_old, reg_new, 1)
        changed = True

    if changed:
        ext_py.write_text(text, encoding="utf-8")
        print("[patched] api/extensions.py -> merged Kanad590 GitHub Pages extension registry")
    else:
        print("[ok] api/extensions.py already includes Kanad590 registry")
    return True


def patch_sarvam_v2(webui_dir: Path) -> bool:
    cfg = webui_dir / "api" / "config.py"
    text = cfg.read_text(encoding="utf-8")
    target = 'if base.endswith("/v1"):'
    replacement = 'if base.endswith(("/v1", "/v2")):'
    if replacement in text:
        print("[ok] api/config.py already supports /v2/models")
        return True
    if target not in text:
        print("[warn] Could not find expected /v1 check in api/config.py", file=sys.stderr)
        return False
    cfg.write_text(text.replace(target, replacement, 1), encoding="utf-8")
    print("[patched] api/config.py -> added /v2/models support")
    return True


def patch_index_mention_dropdown(webui_dir: Path) -> bool:
    html_path = webui_dir / "static" / "index.html"
    text = html_path.read_text(encoding="utf-8")
    changed = False

    dropdown_anchor = '<div class="cmd-dropdown" id="cmdDropdown"></div>'
    dropdown_html = (
        '<div class="cmd-dropdown" id="cmdDropdown"></div>\n'
        '        <div class="composer-mention-dropdown" id="composerMentionDropdown" '
        'role="listbox" aria-label="Profiles and recent chats" hidden></div>'
    )
    if 'id="composerMentionDropdown"' not in text:
        if dropdown_anchor not in text:
            print("[warn] Could not locate #cmdDropdown in static/index.html", file=sys.stderr)
            return False
        text = text.replace(dropdown_anchor, dropdown_html, 1)
        changed = True

    ta_old = '<textarea id="msg" rows="1" enterkeyhint="enter" placeholder="Message Hermes…"></textarea>'
    ta_new = (
        '<textarea id="msg" rows="1" enterkeyhint="enter" '
        'aria-controls="composerMentionDropdown" aria-autocomplete="list" '
        'placeholder="Message Hermes…"></textarea>'
    )
    if 'aria-controls="composerMentionDropdown"' not in text:
        if ta_old not in text:
            print("[warn] Could not locate #msg textarea in static/index.html", file=sys.stderr)
            return False
        text = text.replace(ta_old, ta_new, 1)
        changed = True

    if changed:
        html_path.write_text(text, encoding="utf-8")
        print("[patched] static/index.html -> @mention dropdown & textarea attributes")
    else:
        print("[ok] static/index.html already has @mention markup")
    return True


def patch_style_css(webui_dir: Path) -> bool:
    css_path = webui_dir / "static" / "style.css"
    text = css_path.read_text(encoding="utf-8")
    changed = False

    mention_block = (
        ".composer-mention-dropdown{position:absolute;left:10px;bottom:calc(100% + 5px);width:min(380px,calc(100% - 20px));max-height:min(320px,48vh);overflow-y:auto;padding:5px;border:1px solid var(--border2);border-radius:11px;background:var(--surface);box-shadow:0 -8px 24px rgba(0,0,0,.34);z-index:220;}\n"
        ".composer-mention-dropdown[hidden]{display:none;}\n"
        ".composer-mention-section{padding:7px 9px 4px;color:var(--muted);font-size:10px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;}\n"
        ".composer-mention-option{display:flex;width:100%;align-items:center;gap:9px;padding:8px 9px;border:0;border-radius:7px;background:transparent;color:var(--text);text-align:left;cursor:pointer;font:inherit;}\n"
        ".composer-mention-option:hover,.composer-mention-option[aria-selected=\"true\"]{background:var(--accent-bg);color:var(--accent-text);}\n"
        ".composer-mention-option-main{min-width:0;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:13px;}\n"
        ".composer-mention-option-detail{flex:0 0 auto;color:var(--muted);font-size:10px;}\n"
        ".composer-mention-empty{padding:10px;color:var(--muted);font-size:12px;}"
    )
    if ".composer-mention-dropdown{" not in text:
        anchor = ".cmd-dropdown.open{display:block;}"
        if anchor not in text:
            print("[warn] Could not find .cmd-dropdown.open in static/style.css", file=sys.stderr)
            return False
        text = text.replace(anchor, anchor + "\n" + mention_block, 1)
        changed = True

    feedback_block = (
        ".message-feedback-group{display:inline-flex;align-items:center;gap:1px;margin-left:3px;padding-left:3px;border-left:1px solid var(--border2);}\n"
        ".message-feedback-btn{min-width:27px;min-height:27px;padding:3px;font-size:15px;opacity:.8;}\n"
        ".message-feedback-btn:hover,.message-feedback-btn[aria-pressed=\"true\"]{opacity:1;color:var(--accent-text);background:var(--accent-bg);}\n"
        ".message-feedback-btn[aria-pressed=\"true\"]{box-shadow:inset 0 0 0 1px var(--accent-bg-strong);}\n"
        ".message-feedback-btn:focus-visible{outline:2px solid var(--accent);outline-offset:1px;}"
    )
    if ".message-feedback-group{" not in text:
        anchor = ".msg-action-btn:hover{color:var(--accent-text);background:var(--accent-bg);}"
        if anchor not in text:
            print("[warn] Could not find .msg-action-btn:hover in static/style.css", file=sys.stderr)
            return False
        text = text.replace(anchor, anchor + "\n" + feedback_block, 1)
        changed = True

    mobile_fb = (
        "  .message-feedback-group{gap:1px;margin-left:1px;padding-left:2px;}\n"
        "  .message-feedback-btn{min-width:32px;min-height:34px;padding:4px;font-size:15px;}"
    )
    if ".message-feedback-btn{min-width:32px" not in text:
        anchor = "  .msg-action-btn{min-width:40px;min-height:40px;padding:8px;display:inline-flex;align-items:center;justify-content:center;}"
        if anchor in text:
            text = text.replace(anchor, anchor + "\n" + mobile_fb, 1)
            changed = True

    if changed:
        css_path.write_text(text, encoding="utf-8")
        print("[patched] static/style.css -> @mention + feedback CSS")
    else:
        print("[ok] static/style.css already has @mention + feedback CSS")
    return True


def apply_git_patch_if_needed(webui_dir: Path, patch_name: str, sentinel: tuple[Path, str]) -> bool:
    rel_file, marker = sentinel
    target_file = webui_dir / rel_file
    if marker in target_file.read_text(encoding="utf-8"):
        print(f"[ok] {rel_file} already contains {marker}")
        return True
    patch_file = PATCHES_DIR / patch_name
    res = subprocess.run(
        ["git", "-C", str(webui_dir), "apply", "--3way", str(patch_file)],
        capture_output=True,
        text=True,
    )
    if res.returncode == 0:
        subprocess.run(["git", "-C", str(webui_dir), "reset", "-q"], check=False)
        print(f"[patched] Applied {patch_name} cleanly")
        return True
    print(f"[error] Failed applying {patch_name}:\n{res.stderr}", file=sys.stderr)
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--webui-dir", default=str(Path.home() / "Ai" / "hermes-webui"))
    args = ap.parse_args()
    webui_dir = Path(args.webui_dir).expanduser().resolve()

    checks = [
        patch_custom_extension_registry(webui_dir),
        patch_sarvam_v2(webui_dir),
        patch_index_mention_dropdown(webui_dir),
        patch_style_css(webui_dir),
        apply_git_patch_if_needed(
            webui_dir,
            "02-composer-mentions-messages.patch",
            (Path("static/messages.js"), "_initComposerMentionPicker"),
        ),
        apply_git_patch_if_needed(
            webui_dir,
            "03-message-feedback-ui.patch",
            (Path("static/ui.js"), "_messageFeedbackControlsHtml"),
        ),
    ]
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
