#!/usr/bin/env python3
"""Check dialogue-character budgets in MiniMax drama prompt Markdown."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


SEGMENT_RE = re.compile(
    r"^##\s+(?P<id>P\d+)｜(?P<duration>\d+(?:\.\d+)?)秒(?:｜(?P<title>.*))?$",
    re.MULTILINE,
)
SPOKEN_RE = re.compile(
    r"(?:[\u4e00-\u9fffA-Za-z0-9·]+(?:OS|画外音继续)?)[：:]\s*[“\"](?P<text>.*?)[”\"]"
)
EFFECTIVE_CHAR_RE = re.compile(r"[\u4e00-\u9fffA-Za-z0-9]")


@dataclass(frozen=True)
class SegmentResult:
    segment_id: str
    duration: float
    dialogue_chars: int
    title: str


def count_effective_chars(text: str) -> int:
    return len(EFFECTIVE_CHAR_RE.findall(text))


def inspect_markdown(markdown: str) -> list[SegmentResult]:
    matches = list(SEGMENT_RE.finditer(markdown))
    results: list[SegmentResult] = []
    for index, match in enumerate(matches):
        body_start = match.end()
        body_end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown)
        body = markdown[body_start:body_end]
        lines = re.findall(r"<d>\s*(?:\[[^\]]+\])?([^<]*)</d>", body)
        spoken_text = "".join(lines) if lines else "".join(item.group("text") for item in SPOKEN_RE.finditer(body))
        results.append(
            SegmentResult(
                segment_id=match.group("id"),
                duration=float(match.group("duration")),
                dialogue_chars=count_effective_chars(spoken_text),
                title=(match.group("title") or "").strip(),
            )
        )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Count dialogue characters per net second; not a speech-fit test."
    )
    parser.add_argument("markdown", type=Path, help="Markdown prompt file to inspect")
    args = parser.parse_args()

    content = args.markdown.read_text(encoding="utf-8")
    results = inspect_markdown(content)
    if not results:
        print("No segment headings found. Expected: ## P01｜12秒｜段名", file=sys.stderr)
        return 2

    print("segment\tnet_seconds\tdialogue_chars\tchars_per_second\ttitle")
    for result in results:
        if result.duration <= 0:
            print(f"{result.segment_id}: net duration must be positive", file=sys.stderr)
            return 2
        rate = result.dialogue_chars / result.duration
        print(f"{result.segment_id}\t{result.duration:g}\t{result.dialogue_chars}\t{rate:.2f}\t{result.title}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
