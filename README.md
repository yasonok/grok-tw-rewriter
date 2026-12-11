# grok-tw-rewriter

[![CI](https://github.com/yasonok/grok-tw-rewriter/actions/workflows/ci.yml/badge.svg)](https://github.com/yasonok/grok-tw-rewriter/actions/workflows/ci.yml)

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Turn AI-flavoured Chinese into text that reads like a person wrote it.

The tool runs a deterministic rules pass first (Taiwan wording, full width
punctuation, filler removal), then optionally asks a chat model to tighten
the wording. Without an API key it still works: you get the rules pass and
it says so.

[繁體中文說明](README.zh-TW.md)

## Why

AI-written Traditional Chinese often carries mainland wording, half width
punctuation inside Chinese sentences and empty closing lines. That is the
author's own observation, not a measured statistic.

This project fixes the mechanical part with a table you can read and edit,
and leaves the judgement calls to a model.

## Features

- A Taiwan term table (`grok_tw/terms.py`) you can extend without touching
  any code.
- Protection for quoted speech, URLs, inline code, proper nouns and terms
  that are being discussed rather than used.
- Full width punctuation for Chinese sentences, half width kept for English,
  numbers and code.
- Filler removal: closing clichés, formulaic openings, padding
  connectives.
- An optional model pass that is told to keep every fact, number and proper
  name unchanged.
- A command line and a small local web page.

## Install

The runtime uses only the Python standard library, so the block at the top
of this file is the whole install. `requirements.txt` adds `pytest` and
`ruff`, which are only needed for the tests and the lint step. Python 3.9
or newer; CI runs the tests on 3.9, 3.11 and 3.13.

## Use

```bash
python -m grok_tw.cli "這個視頻的軟件很難用, 但是很快"
python -m grok_tw.cli --file draft.md --offline
python -m grok_tw.cli "文字" --json
python -m grok_tw.cli "文字" --out rewritten.md
```

Web page:

```bash
python -m grok_tw.web --port 8080
```

Open `http://127.0.0.1:8080`, paste text, press the button. The page binds to
`127.0.0.1` only.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `XAI_API_KEY` | (unset) | API key. Only read from the environment. |
| `XAI_BASE_URL` | `https://api.x.ai/v1` | OpenAI-compatible base URL. |
| `XAI_MODEL` | `grok-4` | Chat model name. |

Without a key the tool runs offline and reports that it did.

## Extending the rules

Add a row to `TERM_MAP` in `grok_tw/terms.py`:

```python
TERM_MAP = {
    ...
    "視頻": "影片",
}
```

Longer entries are applied first, so `短視頻` is handled before `視頻`. Add a
name to `PROTECTED_TERMS` when it must never be rewritten, and a phrase to
`FILLERS` when it can be dropped.

## Tests

```bash
python -m pytest -v
ruff check .
```

The suite mocks the model endpoint, so it never calls a real API.

## License

MIT. See `LICENSE`.
