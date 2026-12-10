# Hermes WebUI Extensions & Patches (`Kanad590`)

Personal custom extensions and minimal upgrade-safe core patches for [hermes-webui](https://github.com/nesquena/hermes-webui), packaged so upstream updates never wipe customizations.

## Included WebUI Extensions (`extensions/`)

| Extension | ID | Features | Sidecar |
|---|---|---|---|
| **Rohini Focus** | `rohini-focus` | Dual-mode anti-AI-slop editorial skin (*Rohini Vellum* Light & *Tapas Obsidian* Dark) registered via `registerHermesSkin` | No (`0`) |
| **Emoji Picker** | `emoji-picker` | Composer emoji button & `Alt+E` popover with categories, keyword search, and recent history | No (`0`) |
| **Interactive MCQ Widget** | `mcq-interactive` | Clickable `A–E` / `ক–ঙ` MCQ option cards, KaTeX support, and batch answer submission for exam prep | No (`0`) |
| **Multi-Slash Composer** | `multi-slash` | Enables multiple `/command` tokens and `@mention` + `/command` combos in one composer message | No (`0`) |

## Quick Install (From ANY Machine)

One-line SHA-256 verified install from GitHub Pages:

```bash
curl -sSL https://kanad590.github.io/hermes-webui-extensions/setup.sh | bash
```

Or install from a local clone:

```bash
python3 scripts/install_extensions.py
systemctl --user restart hermes-webui.service
```

## Optional Core-Only Patches (`patches/` + `scripts/apply_core_patches.py`)

Adds one-click Gallery integration (`kanad590.github.io` merged into **Settings → Extensions → Gallery**) plus backend/composer enhancements (`api/config.py` Sarvam `/v2/models`, `@profile` / recent-chat mentions, and inline message feedback) idempotently after any upstream `hermes-webui` pull:

```bash
python3 scripts/apply_core_patches.py --webui-dir ~/Ai/hermes-webui
```
