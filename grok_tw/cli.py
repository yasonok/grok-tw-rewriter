"""Command line for the rewriter.

Examples:

    python -m grok_tw.cli "這個視頻的軟件很難用, 但是很快"
    python -m grok_tw.cli --file draft.md --offline
    python -m grok_tw.cli "文字" --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import rewriter


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Traditional Chinese rewriter")
    parser.add_argument("text", nargs="?", default="", help="text to rewrite")
    parser.add_argument("--file", default="", help="read the text from a file")
    parser.add_argument("--offline", action="store_true",
                        help="run the rules only, never call the model")
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument("--out", default="", help="write the result to a file")
    args = parser.parse_args(argv)

    if args.file:
        source = Path(args.file)
        if not source.is_file():
            parser.error("cannot read the file given to --file")
        text = source.read_text(encoding="utf-8")
    else:
        text = args.text
    if not text.strip():
        parser.error("give a text argument or use --file")

    result = rewriter.rewrite(text, use_api=False if args.offline else None)

    if args.out:
        Path(args.out).write_text(result["text"], encoding="utf-8")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["text"])
        for note in result["notes"]:
            print("- %s" % note, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
