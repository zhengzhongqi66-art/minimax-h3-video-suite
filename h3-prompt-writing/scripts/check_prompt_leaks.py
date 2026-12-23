#!/usr/bin/env python3
"""Check ONE final H3 body for planning leaks and shot timing. Never auto-edit."""
import argparse
import json
from pathlib import Path
import re
import sys

# Deliberately do not ban [Shot n], timecodes, <Picture n> or ordinary numbers.
RULES = {
    "local_path": re.compile(
        r"(?i)(?:\bfile:/+|(?<![A-Za-z0-9])[A-Z]:[\\/]|\\\\[^\\\s]+\\|"
        r"(?:^|[\s:：('\"=])(?:\.\.?/|~/|/(?:home|users|tmp|mnt|var|private|data|volumes|root|workspace|media|opt)/)|"
        r"(?:^|[\s:：('\"=])(?:\.\.?\\|~\\))"),
    "evidence_file": re.compile(
        r"(?i)(?<![a-z0-9])(?:manifest\.json|candidates\.json|pairs\.json|"
        r"(?:frame|sheet|contact[_-]?sheet|evidence)[-_]?\d+\.(?:png|jpe?g|webp)|"
        r"[^\s:]+[/\\][^\s/\\]+\.(?:png|jpe?g|webp|mp4|mov|wav|srt))(?![a-z0-9])"),
    "review_marker": re.compile(
        r"(?i)(?<![a-z0-9_])(?:EV\d{3,}|visual_content_reviewed|audio_content_reviewed|"
        r"narrative_review|source_sha256|scope_digest|WAITING_FOR_CONFIRMATION|"
        r"decoder_index|source_range|target_range|[a-f0-9]{64})(?![a-z0-9_])"),
    "batch_label": re.compile(
        r"(?i)(?<![A-Za-z0-9])(?:GEN[_ -]?\d{2,}|Group\s*#?\s*\d+)(?![A-Za-z0-9])|"
        r"第[零〇一二三四五六七八九十百两0-9０-９]+组"),
}

# Inspect shot headings in the visual field, never references in other fields.
SUMMARY = re.compile(r"(?im)^[ \t]*summary[ \t]*:[ \t]*")
SUMMARY_END = re.compile(
    r"(?im)^[ \t]*(?:retention_analysis|detailed_description|integrated_multimodal_description|"
    r"overall_soundscape|non_diegetic_music|subject_definitions)[ \t]*:"
)
VISUAL = re.compile(r"(?im)^[ \t]*(?:integrated_multimodal_description|detailed_description)[ \t]*:[ \t]*")
SOUND = re.compile(r"(?im)^[ \t]*(?:overall_soundscape|non_diegetic_music)[ \t]*:")
SHOT = re.compile(
    r"(?im)(?:^|(?<=[.!?。！？;；])|(?<=</d>))[ \t]*\[shot[ \t]+[0-9]+\]"
    r"|\[shot[ \t]+[0-9]+\](?=[ \t]+At[ \t]+(?:approximately[ \t]+)?\d+:)"
)
CUT = re.compile(r"[ \t]+At ([0-9]{2}):([0-5][0-9])\.([0-9]{3}),")
PLAN = re.compile(
    r"(?im)(?:^|(?<=[\].!?。！？;；]))[ \t]*(?:[-*#]+[ \t]*)?(?:"
    r"(?:counts?|beats?)\s*[0-9]+(?:\s*[-–—~]\s*[0-9]+)?"
    r"|第?\s*[0-9]+(?:\s*[-–—~至]\s*[0-9]+)?\s*拍"
    r"|(?:情绪节拍|招式|分镜|动作阶段)\s*[0-9]+"
    r"|(?:choreography|storyboard|beat sheet|分镜表|编舞表|情绪节拍表)"
    r")[ \t]*[:：]"
)


GUIDES = (0, 5, 22, 39, 56)
LIMITS = {"Picture": 9, "Video": 3, "Audio": 3}
SLOT = re.compile(r"<(Picture|Video|Audio)[ \t]+([0-9]+)>", re.I)
LITERAL = re.compile(r'(?is)<d>.*?</d>|"[^"\n]*"|“[^”\n]*”|「[^」\n]*」|‘[^’\n]*’|'
                     r"(?<!\w)'[^'\n]*'(?!\w)")


def without_literals(text):
    """Mask spoken words and screen text without shifting source locations."""
    def blank(m):
        raw = m.group()
        keep = 4 if raw.lower().endswith("</d>") else 0
        return re.sub(r"[^\n]", " ", raw[:len(raw)-keep]) + raw[len(raw)-keep:]
    return LITERAL.sub(blank, text)


def references(body, slots=None):
    # slots means actual numbered inputs, not uploaded files or the master track.
    used = {kind: set() for kind in LIMITS}
    for m in SLOT.finditer(without_literals(body)):
        kind, number = m[1].title(), m[2]
        if number not in {str(i) for i in range(1, LIMITS[kind] + 1)} or m[0] != f"<{kind} {number}>":
            yield {"code": "slot_invalid", "kind": kind, "line": body.count("\n", 0, m.start()) + 1}
        else:
            used[kind].add(int(number))
    for idx, (kind, seen) in enumerate(used.items()):
        count = slots[idx] if slots is not None else max(seen, default=0)
        if not 0 <= count <= LIMITS[kind]:
            yield {"code": "slot_capacity", "kind": kind, "count": count}
        elif seen != set(range(1, count + 1)):
            yield {"code": "slot_mismatch", "kind": kind, "count": count, "seen": sorted(seen)}


def _finding(body, code, offset):
    return {"code": code, "line": body.count("\n", 0, offset) + 1,
            "column": offset - body.rfind("\n", 0, offset)}


def timeline(body, frames=None, guide=None):
    masked = without_literals(body)
    summary = SUMMARY.search(masked)
    if summary:
        end = SUMMARY_END.search(masked, summary.end())
        for match in PLAN.finditer(masked[summary.end():end.start() if end else None]):
            yield _finding(body, "planning_heading", summary.end() + match.start())

    field = VISUAL.search(masked)
    if not field:
        return  # Input may be a fragment, not a complete H3 prompt.
    sound = SOUND.search(masked, field.end())
    text = masked[field.end():sound.start() if sound else None]

    def issue(code, pos):
        return _finding(body, code, field.end() + pos)

    for match in PLAN.finditer(text):
        yield issue("planning_heading", match.start())
    # A reference such as "[Shot 1] 的构图" is not a new cut.
    shots = [m for m in SHOT.finditer(text)
             if not re.match(r"\s*(?:的|中(?:的|所)|所示|[，、)）])", text[m.end():m.end()+12])]
    if not shots:
        yield issue("missing_shot", 0)
    # Only explicit cuts are checkable. Round the first new frame to the
    # timestamp's nearest millisecond (e.g. 5/24 s is written 00:00.208).
    guide_ms = (guide * 1000 + 12) // 24 if guide is not None else None
    last_ms = 0
    for number, shot in enumerate(shots, 1):
        if shot[0].strip() != f"[Shot {number}]":
            yield issue("shot_sequence", shot.start())
        if number == 1:
            if re.match(r"(?i)\s*(?:at\s+)?\d+:\d+", text[shot.end():shot.end()+48]):
                yield issue("first_shot_time", shot.start())
            continue
        stamp = CUT.match(text, shot.end())
        if not stamp:
            yield issue("cut_timestamp", shot.start())
            continue
        minutes, seconds, ms = map(int, stamp.groups())
        when = (60 * minutes + seconds) * 1000 + ms
        if when <= last_ms:
            yield issue("cut_order", shot.start())
        if guide_ms is not None and when < guide_ms:
            yield issue("cut_in_guide", shot.start())
        if frames is not None and when * 24 >= frames * 1000:
            yield issue("cut_outside_segment", shot.start())
        last_ms = when


def locate(body, frames=None, slots=None, guide=None):
    for line_no,line in enumerate(body.splitlines(),1):
        for code,pat in RULES.items():
            for match in pat.finditer(line):
                yield {"code":code,"line":line_no,"column":match.start()+1}

    yield from timeline(body, frames, guide)
    yield from references(body, slots)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file",type=Path,help="UTF-8 file containing one model input block, no notes")
    ap.add_argument("--frames", type=int, help="Actual segment length at 24 fps, including guide frames")
    ap.add_argument("--guide", type=int, choices=GUIDES,
                    help="Known guide frames; check explicit cut timestamps only. Omit if unknown.")
    ap.add_argument("--slots", type=int, nargs=3, metavar=("PICTURES","VIDEOS","AUDIOS"),
                    help="Actual counts for this segment after video splitting")
    args=ap.parse_args()
    if args.frames is not None and args.frames <= 0:
        ap.error("--frames must be positive")
    if args.guide is not None and args.frames is not None and args.guide >= args.frames:
        ap.error("--guide must be shorter than --frames")
    if args.slots and min(args.slots) < 0:
        ap.error("--slots counts cannot be negative")
    try:
        if not args.file.is_file() or args.file.stat().st_size > 2000000:
            raise ValueError("Expected a local prompt file")
        body=args.file.read_text(encoding="utf-8-sig")
        if not body.strip():
            raise ValueError("Empty prompt")
    except (OSError,ValueError):
        print("Unreadable or empty local UTF-8 input (limit 2 MB).",file=sys.stderr)
        return 2
    issues=list(locate(body,args.frames,args.slots,args.guide))
    print(json.dumps({"findings":issues,"semantic_review":False},ensure_ascii=False))
    return 1 if issues else 0

if __name__=="__main__":
    sys.exit(main())
