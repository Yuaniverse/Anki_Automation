# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

A single-purpose Windows desktop tool that turns LLM-generated English vocabulary explanations (in Traditional Chinese) into Anki cloze cards. The user prompts an LLM to explain a word **as structured JSON** (schema below), copies that JSON to the clipboard, runs the tool, and a card is created in Anki via AnkiConnect — complete with English TTS audio of the word.

The whole pipeline lives in [add_to_anki.py](add_to_anki.py); there is no package structure.

> **Design note:** the tool used to heuristically *parse* free-form Markdown the LLM produced. That was fragile (every LLM wording change needed a new rule). The structure now lives in the LLM's output contract (a fixed JSON schema), so the tool only validates, fills a template, and imports — no guessing.

## Commands

```powershell
# Run against current clipboard contents (Anki must be open with AnkiConnect)
python add_to_anki.py

# Run the render test harness — feeds sample JSON, writes front/back HTML to out.txt
python test_examples.py

# Standalone TTS smoke test — generates test_david.wav (legacy SAPI5 check)
python tts_test.py

# Build the distributable exe (output in dist/add_to_anki.exe)
# --collect-all edge_tts is required, or the bundled exe crashes at runtime on missing modules
python -m PyInstaller --onefile --noconsole --collect-all edge_tts add_to_anki.py
```

`run_anki.bat` just launches the prebuilt `dist/add_to_anki.exe` — this is how the user runs it day-to-day (via a desktop shortcut).

There is no automated test runner; `test_examples.py` is a manual eyeball check — run it and inspect `out.txt` after changing the render/parse logic.

## Architecture

The flow in `add_to_anki.py` is linear (`__main__` at the bottom):

1. **`get_clipboard_text()`** — reads the clipboard via `pyperclip`.
2. **`parse_card_json(raw)`** — tolerant JSON parse (strips ```` ```json ```` fences and surrounding noise; falls back to first-`{`..last-`}`). Returns the card dict.
3. **`render_front(data)` / `render_back(data)`** — map the dict's fields onto the cloze HTML template. Return `(word, front_html)` and `back_html`.
4. **`add_to_anki(...)`** — POSTs an `addNotes` payload to AnkiConnect at `http://127.0.0.1:8765`.

### Input contract (JSON schema)

The LLM is prompted to emit JSON only — no Markdown, no conversational tail. This schema (mirrored in the top-of-file comment in `add_to_anki.py`) is the source of truth for the contract:

```
{ "word": str, "pos": str, "definition": str,
  "synonyms":    [{ "pos": str, "words": [str, ...] }, ...],
  "examples":    [{ "en": str, "zh": str, "mnemonic": str }, ...],
  "collocations":[{ "phrase": str, "meaning": str }, ...] }
```

Rendering rules baked into the code:

- **Front** `{{c1::word}}` = the word; `{{c2::...}}` = `pos, definition` + a `<ul>` of synonyms. A synonym group with a `pos` renders as one `<li><b>pos:</b> w1, w2</li>`; an empty `pos` renders one `<li>` per word.
- **Back** = `例句` (each example: `en`, then `zh`, then a bolded `記憶錨點:`), then `常見搭配詞` (one `&bull;` line per collocation). Examples are separated by a blank line.
- **Missing fields degrade gracefully** — empty arrays/strings just omit that block; no field is required except `word` (needed for the cloze and audio filename).

### HTML escaping

All dynamic text goes through `esc()` (`html.escape`, quote=False); structural tags (`<b>`, `<br>`, `<ul>`, `<li>`) are concatenated as literals around the escaped values. There is **no** escape-then-unescape dance — never wrap a tag in `esc()`, and never `esc()` a string that already contains intended HTML.

### TTS (`generate_audio_base64`)

Primary engine is **edge-tts** (Microsoft Edge neural voices, `en-US-AvaNeural`, `rate="-10%"`), producing an **mp3** that's base64-encoded onto the note's `背面額外` field. Requires network access. On any failure it falls back to **Windows SAPI5** (`_generate_sapi_audio_base64`, Microsoft David Desktop, **wav**), which is offline/Windows-only. The function returns `(base64, ext)` so the filename extension tracks which engine was used.

## Anki coupling

The note creation in `add_to_anki()` is hard-coded to a specific Anki setup — changing any of these requires the user's Anki to match:

- **Deck**: `英文` (set via `deck_name` in `__main__`).
- **Note type / model**: `克漏字` (cloze).
- **Fields**: `文字` (front) and `背面額外` (back).
- **Tag**: `自動化匯入`.

Anki must be running with the AnkiConnect add-on listening on port 8765.

## Conventions

- Code comments, docstrings, and `print()` output are in Traditional Chinese — match this when editing.
- The JSON schema (top-of-file comment in `add_to_anki.py`, mirrored in the Architecture section above) is the contract's source of truth. If you change it, update the comment, the schema block here, and the renderers together. The renderers tolerate field aliases where the LLM has drifted (e.g. collocation meaning accepts both `meaning` and `zh`).
- `out.txt` is generated by `test_examples.py`. `訓練資料.txt` and `提示詞範本.md` are **stale** — pre-refactor free-form Markdown examples and an outdated prompt draft; ignore them, do not treat either as authoritative.
