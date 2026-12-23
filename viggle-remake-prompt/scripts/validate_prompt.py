"""Check Remake prompt structure and optional current-adapter metadata, offline."""
import argparse
import json
from pathlib import Path
import re
import sys

SECTIONS = ['subject_definitions', 'summary', 'retention_analysis',
            'detailed_description', 'overall_soundscape', 'non_diegetic_music']
HEADER = re.compile(r'^(' + '|'.join(SECTIONS) + r')\s*:\s*', re.M)
LABEL = re.compile(r'<(Video|Picture|Subject|Audio) ([1-9]\d*)>')
TIME = re.compile(r'(?<![\d:])(\d{2,}):([0-5]\d)(?:\.(\d{1,3}))?(?!\d|[:.]\d)')
SHOT = re.compile(r'^\[Shot ([1-9]\d*)\]', re.M)
CUT = re.compile(r'[ \t]+(?:(?:At|From)[ \t]+)?' + TIME.pattern, re.I)
# Dialogue and literal signage are content, not timestamps or shot references.
LITERAL = re.compile(
    r'<d>.*?</d>|"[^"\r\n]*"|“[^”\r\n]*”|‘[^’\r\n]*’|「[^」\r\n]*」|'
    r"(?<!\w)'[^'\r\n]*'(?!\w)", re.I | re.S)
# "and" marks an endpoint only in "between <time> and <time>", not on two clock faces.
TIME_GAP = r'(?:\s+(?:about|approximately|roughly))?\s+'
TIME_CUE = re.compile(
    rf'(?:\b(?:at|from|around|by|until|to|through|before|after|between|about|approximately){TIME_GAP}'
    rf'|\bbetween{TIME_GAP}{TIME.pattern}\s+and{TIME_GAP}'
    r'|\bframe\s+\d+\s*\(\s*|[-–—]\s*)$', re.I)


def milliseconds(stamp):
    return (60 * int(stamp[1]) + int(stamp[2])) * 1000 + int((stamp[3] or '').ljust(3, '0'))


def check_shots(detail, text, errors):
    """Only a shot heading advances the cut clock. Return the last cut in ms."""
    headings = list(SHOT.finditer(detail))
    shots = [int(h[1]) for h in headings]
    if shots != list(range(1, len(shots) + 1)) or not shots:
        errors.append('Start actual shot paragraphs with [Shot 1], [Shot 2], ... in order.')
    if set(int(n) for n in re.findall(r'\[Shot ([1-9]\d*)\]', text)) - set(shots):
        errors.append('A referenced Shot has no shot paragraph in detailed_description.')
    last = 0
    for head in headings[1:]:
        stamp = CUT.match(detail, head.end())
        if not stamp:
            errors.append(f'{head[0]} needs a source cut time, e.g. At 00:01.000, ...')
            continue
        current = milliseconds(stamp)
        if current <= last:
            errors.append(f'{head[0]} cut times must be positive and strictly increasing.')
        last = max(last, current)
    return last


def validate(text, request=None):
    errors, warnings = [], []
    report = {'errors': errors, 'warnings': warnings}
    headers = list(HEADER.finditer(text))
    if [h.group(1) for h in headers] != SECTIONS:
        errors.append('Use all six sections once, in the documented order.')
    bodies = {h.group(1): text[h.end():headers[i + 1].start() if i + 1 < len(headers) else len(text)].strip()
              for i, h in enumerate(headers)}
    for name in SECTIONS:
        if name in bodies and not bodies[name]:
            errors.append(f'Empty section: {name}')
    definitions = bodies.get('subject_definitions', '')
    defined = set(LABEL.findall(definitions))
    used = set(LABEL.findall(text))
    for kind, number in sorted(used - defined):
        errors.append(f'Undefined label: <{kind} {number}>')
    if ('Video', '1') not in defined:
        errors.append('Define <Video 1> as the source video.')
    if any(kind == 'Video' and number != '1' for kind, number in used):
        errors.append('This Remake adapter accepts one source video: <Video 1>.')
    if not bodies.get('summary', '').startswith('['):
        errors.append('summary must begin with a bracketed task-type prefix.')
    detail = LITERAL.sub(' ', bodies.get('detailed_description', ''))
    timeline = LITERAL.sub(' ', text)
    last_cut = check_shots(detail, timeline, errors)
    if text.count('<d>') != text.count('</d>'):
        errors.append('Unbalanced dialogue tags.')
    if re.search(r'\b(?:TODO|TBD)\b|\{\{.+?\}\}|\[待[^\]]*\]', text):
        errors.append('Unresolved template placeholder; label this as a draft or complete it.')
    if request is None:
        warnings.append('No request metadata: duration bounds, pins, and platform parameters were not checked.')
    elif not isinstance(request, dict):
        errors.append('request.json must contain an object.')
    else:
        if request.get('mode') not in ('swap', 'edit'):
            errors.append('mode must be swap or edit.')
        if request.get('fps') != 24:
            errors.append('The current Remake adapter requires fps=24.')
        frames = request.get('frames')
        valid_frames = type(frames) is int and 90 <= frames <= 345 and (frames - 5) % 17 == 0
        valid_content = frames if valid_frames else 0
        if not valid_frames:
            errors.append('frames must be 17n+5 in the range 90..345.')
        else:
            duration = frames / 24
            report.update(duration_seconds=duration, last_frame_time_seconds=(frames - 1) / 24)
            valid_content = request.get('valid_frames', frames)
            adapter = request.get('frame_adapter')
            if adapter not in (None, 'native_tail_pad_trim_v1', 'pre_padded_tail_trim'):
                errors.append('Unknown frame_adapter; use the verified native adapter or pre-padded source route.')
            if type(valid_content) is not int or not 1 <= valid_content <= frames:
                errors.append('valid_frames must be an integer in 1..frames.')
                valid_content = frames
            expected_frames = max(90, 5 + 17 * ((valid_content - 5 + 16) // 17))
            if adapter is not None:
                if frames != expected_frames:
                    errors.append('frames must be the smallest legal 17n+5 length at or above valid_frames (minimum 90).')
                if request.get('padding_frames') != frames - valid_content:
                    errors.append('padding_frames must equal frames - valid_frames.')
                if request.get('trim_rendered_to_first_frames') != valid_content:
                    errors.append('Declare trim_rendered_to_first_frames=valid_frames so padding cannot enter the delivery.')
            elif valid_content != frames or request.get('padding_frames', 0) != 0:
                errors.append('Declare a verified frame_adapter when using temporary tail padding.')
            if request.get('render_frames', frames) != frames:
                errors.append('render_frames must equal the official frames input.')
            content_duration = valid_content / 24
            report['content_duration_seconds'] = content_duration
            if last_cut * 24 >= valid_content * 1000:
                errors.append('A cut must start before the end of real content, not in padding.')
            # Interval ends may equal N/24 (with timestamp rounding); cuts cannot.
            for match in TIME.finditer(timeline):
                if not match[3] and not TIME_CUE.search(timeline, max(0, match.start() - 64), match.start()):
                    continue  # A bare HH:MM such as "the clock reads 12:30".
                if milliseconds(match) * 24 > (valid_content * 1000 + 24):
                    errors.append(f'Timestamp {match[0]} exceeds real content duration {content_duration:.6f} seconds.')
        edge = request.get('short_edge', 480)
        if type(edge) is not int or not (480 <= edge <= 736 and (edge - 480) % 32 == 0):
            errors.append('short_edge is outside the current node schema (480..736, step 32).')
        elif edge not in (480, 736):
            warnings.append('Official examples document short_edge 480 and 736; this intermediate size needs a render test.')
        source = request.get('source', {})
        if not isinstance(source, dict):
            errors.append('source must be an object.')
        else:
            if 'fps' not in source:
                warnings.append('Source fps was not measured.')
            elif source['fps'] != 24:
                errors.append('Convert the source to 24fps before using this adapter.')
            if 'frames' not in source:
                warnings.append('Source frame count was not measured.')
            elif type(source['frames']) is not int or source['frames'] < 1:
                errors.append('source.frames must be a positive integer.')
            elif valid_frames:
                if request.get('frame_adapter') == 'native_tail_pad_trim_v1':
                    if source['frames'] != valid_content:
                        errors.append('Native adapter input must contain exactly valid_frames real frames, without materialized padding.')
                elif request.get('frame_adapter') == 'pre_padded_tail_trim':
                    if source['frames'] != frames:
                        errors.append('Pre-padded source must contain exactly frames frames.')
                elif source['frames'] < frames:
                    errors.append('The unadapted official node needs source.frames >= frames.')
        refs = request.get('references', [])
        if not isinstance(refs, list) or not 1 <= len(refs) <= 4 or not all(isinstance(r, dict) for r in refs):
            errors.append('references must contain 1..4 image objects.')
        else:
            if [r.get('picture') for r in refs] != list(range(1, len(refs) + 1)):
                errors.append('Picture numbers must match the connected order: 1..N.')
            expected = {str(i) for i in range(1, len(refs) + 1)}
            if {n for kind, n in used if kind == 'Picture'} != expected:
                errors.append('Picture labels do not match the connected references.')
            pins = [r.get('pin') for r in refs]
            bound = [p is not None for p in pins]
            if any(bound) and not all(bound):
                errors.append('Provide one pin per connected reference, or leave all pins empty.')
            if all(bound):
                for pin in pins:
                    if type(pin) is not int or pin < 0 or (valid_frames and pin >= valid_content):
                        errors.append(f'Invalid zero-based window pin: {pin!r}')
                if all(type(p) is int for p in pins):
                    report['pins_csv'] = ', '.join(map(str, pins))
            elif not any(bound):
                report['pins_csv'] = ''
            if any(not r.get('file') for r in refs):
                warnings.append('Some reference filenames are not assigned; asset readiness is unverified.')
            required_boundaries = request.get('required_boundary_references', [])
            if not isinstance(required_boundaries, list):
                errors.append('required_boundary_references must be a list.')
            else:
                for boundary in required_boundaries:
                    if not isinstance(boundary, dict) or boundary.get('target_status') != 'ready' or not boundary.get('file'):
                        errors.append('A forced seam still lacks its repainted target reference; raw source frames are not ready targets.')
                    elif type(boundary.get('pin')) is not int or not 0 <= boundary['pin'] < valid_content:
                        errors.append('A seam pin must identify a real content frame, never a temporary padding frame.')
                    elif boundary.get('role') == 'incoming_frame_zero' and boundary['pin'] != 0:
                        errors.append('An incoming continuous seam must bind the next source frame at local pin 0.')
                    elif boundary.get('role') == 'outgoing_last_valid_frame' and boundary['pin'] != valid_content - 1:
                        errors.append('An outgoing continuous seam must bind the last real content frame.')
                    elif not any(r.get('file') == boundary['file'] and r.get('pin') == boundary.get('pin') for r in refs):
                        errors.append('A required seam reference is not connected at its required local pin.')
        if request.get('audio') not in ('preserve_source', 'silent'):
            errors.append('Current adapter audio must be preserve_source or silent; other goals need a separate audio stage.')
        if request.get('audio') == 'silent' and '<d>' in text:
            warnings.append('Dialogue text cannot create speech when the source audio input is disconnected.')
        if any(kind == 'Audio' for kind, _ in used):
            warnings.append('The current adapter has no independent Audio reference input; verify these labels are actually supported.')
    report['valid'] = not errors
    report['scope'] = 'Mechanical format/metadata check only; no visual, semantic, audio, or render verification.'
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prompt', type=Path, required=True)
    parser.add_argument('--request', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    try:
        text = args.prompt.read_text(encoding='utf-8-sig')
        request = json.loads(args.request.read_text(encoding='utf-8-sig')) if args.request else None
        report = validate(text, request)
    except (OSError, ValueError) as exc:
        report = {'valid': False, 'errors': [str(exc)], 'warnings': []}
    result = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(result, encoding='utf-8')
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    print(result, end='')
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
