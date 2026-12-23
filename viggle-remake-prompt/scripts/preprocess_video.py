"""Offline 24fps normalization, reviewed-cut segmentation and seam-reference extraction."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from fractions import Fraction

FPS, MIN_FRAMES, MAX_FRAMES, SAMPLE_RATE = 24, 90, 345, 48000
LEGAL = tuple(range(MIN_FRAMES, MAX_FRAMES + 1, 17))


def run(args):
    args = list(map(str, args))
    if args[0] == 'ffprobe':
        args[1:1] = ['-protocol_whitelist', 'file,pipe']
    elif args[0] == 'ffmpeg':
        restricted = [args[0]]
        for argument in args[1:]:
            if argument == '-i':
                restricted += ['-protocol_whitelist', 'file,pipe']
            restricted.append(argument)
        args = restricted
    result = subprocess.run(args, capture_output=True, check=False)
    if result.returncode:
        raise ValueError('Media command failed: ' + result.stderr.decode('utf-8', 'replace')[-1800:])
    return result.stdout


def ffmpeg(*args):
    return run(['ffmpeg', '-hide_banner', '-nostdin', '-v', 'error', '-n', *map(str, args)])


def probe(path):
    return json.loads(run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)]))


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def count_frames(path):
    data = json.loads(run(['ffprobe', '-v', 'error', '-select_streams', 'V:0', '-count_frames',
                          '-show_entries', 'stream=nb_read_frames,r_frame_rate', '-of', 'json', str(path)]))
    stream = data['streams'][0]
    if Fraction(stream['r_frame_rate']) != FPS:
        raise ValueError('Prepared video is not 24fps.')
    return int(stream['nb_read_frames'])


def render_length(valid):
    if type(valid) is not int or not 1 <= valid <= MAX_FRAMES:
        raise ValueError('A content window must contain 1..345 frames; split longer sources first.')
    return next(n for n in LEGAL if n >= valid)


def plan(total, cuts):
    if type(total) is not int or total <= 0:
        raise ValueError('Video must contain at least one frame.')
    if any(type(c) is not int or not 0 < c < total for c in cuts) or len(cuts) != len(set(cuts)):
        raise ValueError('Cuts must be unique integer indices of the first frame of a new shot, inside the video.')
    cuts = sorted(cuts)
    result, start = [], 0
    while total - start > MAX_FRAMES:
        # Avoid a tiny tail and do not split a very short shot into its own job.
        latest = min(start + MAX_FRAMES, total - MIN_FRAMES)
        choices = [c for c in cuts if start + MIN_FRAMES <= c <= latest]
        end = max(choices) if choices else latest
        result.append((start, end, 'confirmed_hard_cut' if choices else 'forced_continuous'))
        start = end
    result.append((start, total, 'end_of_video'))
    return [{'index': i + 1, 'start_frame': a, 'end_frame_exclusive': b,
             'valid_frames': b - a, 'render_frames': render_length(b - a),
             'padding_frames': render_length(b - a) - (b - a), 'boundary_after': kind,
             'internal_hard_cuts': [c - a for c in cuts if a < c < b]}
            for i, (a, b, kind) in enumerate(result)]


def extract_indices(video, indices, output):
    output.mkdir(parents=True, exist_ok=False)
    selected = sorted(set(indices))
    for offset in range(0, len(selected), 100):
        batch = selected[offset:offset + 100]
        expression = '+'.join(f'eq(n\\,{n})' for n in batch)
        prefix = f'batch-{offset:06d}-'
        ffmpeg('-i', video, '-vf', 'select=' + expression, '-fps_mode', 'vfr',
               '-frames:v', len(batch), output / (prefix + '%04d.png'))
        paths = sorted(output.glob(prefix + '*.png'))
        if len(paths) != len(batch):
            raise ValueError('Could not extract every requested source frame.')
        for path, index in zip(paths, batch):
            path.rename(output / f'frame-{index:09d}.png')


def verify_scan(task, info):
    source = info['source']
    original = Path(source['file'])
    if original.is_file() and digest(original) != source['sha256']:
        raise ValueError('Original source changed since scan; use a new task for the new version.')
    for key in ['normalized_video', 'master_audio']:
        record = info.get(key)
        if record and digest(task / record['file']) != record['sha256']:
            raise ValueError('Prepared media bytes changed; rescan instead of reusing old indices.')


def scan(video, output, threshold):
    video = video.resolve()
    if not video.is_file():
        raise ValueError('Supply a local video file.')
    if output.exists():
        raise ValueError('Use a new scan output directory.')
    metadata = probe(video)
    stream = next(s for s in metadata['streams'] if s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic'))
    original_hash = digest(video)
    first = json.loads(run(['ffprobe', '-v', 'error', '-select_streams', 'V:0', '-read_intervals', '%+#64',
                           '-show_frames', '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json', str(video)]))
    origin = float(first['frames'][0]['best_effort_timestamp_time'])
    if not math.isfinite(origin):
        raise ValueError('Cannot establish the first decoded video timestamp.')
    output.mkdir(parents=True)
    normalized = output / 'normalized_24fps.mp4'
    ffmpeg('-copyts', '-i', video, '-map', f'0:{stream["index"]}', '-an', '-vf',
           'setpts=PTS-STARTPTS,fps=24,pad=ceil(iw/2)*2:ceil(ih/2)*2',
           '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p',
           '-video_track_timescale', '24000', normalized)
    total = count_frames(normalized)
    audio = next((s for s in metadata['streams'] if s['codec_type'] == 'audio'), None)
    master = None
    if audio:
        untrimmed = output / 'audio_aligned_untrimmed.wav'
        ffmpeg('-copyts', '-i', video, '-map', f'0:{audio["index"]}', '-vn', '-af',
               f'asetpts=PTS-({origin:.12f})/TB,aresample=48000:async=1:first_pts=0',
               '-c:a', 'pcm_f32le', untrimmed)
        master = output / 'master_audio.wav'
        ffmpeg('-i', untrimmed, '-af', f'apad,atrim=end_sample={total * 2000},asetpts=N/SR/TB',
               '-c:a', 'pcm_f32le', master)
        audio_stream = next(s for s in probe(master)['streams'] if s['codec_type'] == 'audio')
        if int(audio_stream['sample_rate']) != SAMPLE_RATE or int(audio_stream['duration_ts']) != total * 2000:
            raise ValueError('Master audio does not match the normalized video duration.')
    log = run(['ffmpeg', '-hide_banner', '-nostdin', '-v', 'error', '-i', str(normalized), '-an',
               '-vf', f'scdet=threshold={threshold},metadata=mode=print:key=lavfi.scd.time:file=-',
               '-f', 'null', '-']).decode('utf-8', 'replace')
    current, cuts = None, []
    for line in log.splitlines():
        match = re.match(r'frame:(\d+)', line)
        if match:
            current = int(match[1])
        if line.startswith('lavfi.scd.time=') and current is not None and 0 < current < total:
            cuts.append(current)
    cuts = sorted(set(cuts))
    if cuts:
        extract_indices(normalized, [n for c in cuts for n in range(max(0, c - 2), min(total, c + 3))], output / 'cut_pairs')
    pairs = ['<!doctype html><meta charset="utf-8"><title>Hard-cut candidates</title>',
             '<p>Candidate detection only. Inspect both frames before confirming a hard cut.</p>']
    for c in cuts:
        pairs.append(f'<h3>Candidate {c} / {c/FPS:.6f}s</h3>')
        for n in range(max(0, c - 2), min(total, c + 3)):
            path = f'cut_pairs/frame-{n:09d}.png'
            pairs.append(f'<a href="{path}"><img src="{path}" width="300"></a> frame {n}')
    (output / 'cut_review.html').write_text('\n'.join(pairs), encoding='utf-8')
    if digest(video) != original_hash:
        raise ValueError('Original source changed during processing.')
    info = {'version': 1, 'fps': FPS, 'source': {'file': str(video), 'sha256': original_hash,
            'video_origin_pts_s': origin, 'metadata': metadata},
            'normalized_video': {'file': normalized.name, 'sha256': digest(normalized), 'frames': total,
             'duration_s': total/FPS, 'normalization': 'CFR resampling, no speed change; odd dimensions padded by at most one pixel'},
            'master_audio': {'file': master.name, 'sha256': digest(master)} if master else None,
            'audio_content_reviewed': False, 'candidate_cut_frames': cuts, 'scene_threshold': threshold,
            'hard_cuts_reviewed': False}
    write(output / 'scan.json', info)
    write(output / 'cut_decisions.example.json', {'normalized_sha256': info['normalized_video']['sha256'],
                                                'confirmed_cut_frames': [], 'note': 'Fill after visual review. Add missed cuts if verified.'})
    print(f'Normalized {total} frames at 24fps; {len(cuts)} candidate cuts. Review cut_review.html before prepare.')


def prepare(task, decisions, pad_source=False):
    info = read(task / 'scan.json')
    verify_scan(task, info)
    cuts = []
    if decisions:
        decision = read(decisions)
        if decision.get('normalized_sha256') != info['normalized_video']['sha256']:
            raise ValueError('Cut decisions belong to another normalized file.')
        cuts = decision['confirmed_cut_frames']
    rows = plan(info['normalized_video']['frames'], cuts)
    output = task / 'segments'
    output.mkdir(exist_ok=False)
    video = task / info['normalized_video']['file']
    for row in rows:
        folder = output / f'{row["index"]:03d}'
        folder.mkdir()
        a, b = row['start_frame'], row['end_frame_exclusive']
        count = row['render_frames'] if pad_source else row['valid_frames']
        path = folder / 'source.mp4'
        vf = f'trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS'
        if pad_source:
            vf += f',tpad=stop_mode=clone:stop={row["padding_frames"]}'
        command = ['-i', video]
        if info['master_audio']:
            command += ['-i', task / info['master_audio']['file'], '-filter_complex',
                        f'[0:v]{vf}[v];[1:a]atrim=start_sample={a*2000}:end_sample={b*2000},asetpts=N/SR/TB,'
                        f'apad,atrim=end_sample={count*2000}[a]', '-map', '[v]', '-map', '[a]', '-c:a', 'aac', '-b:a', '192k']
        else:
            command += ['-vf', vf, '-an']
        ffmpeg(*command, '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path)
        if count_frames(path) != count:
            raise ValueError('Segment frame count does not equal the declared loaded source length.')
        row.update(file=str(path.relative_to(task)).replace('\\', '/'), sha256=digest(path),
                   source_time_range_s=[a/FPS, b/FPS], trim_rendered_to_first_frames=row['valid_frames'],
                   loaded_source_frames=count,
                   frame_adapter='pre_padded_tail_trim' if pad_source else 'native_tail_pad_trim_v1',
                   required_boundary_references=[])
    boundaries = []
    for previous, following in zip(rows, rows[1:]):
        if previous['boundary_after'] != 'forced_continuous':
            continue
        boundary = task / 'boundaries' / f'{previous["index"]:03d}-{following["index"]:03d}'
        end, start = previous['end_frame_exclusive'] - 1, following['start_frame']
        extract_indices(video, [end, start], boundary)
        left, right = boundary / f'frame-{end:09d}.png', boundary / f'frame-{start:09d}.png'
        left.rename(boundary / 'prev_last_source.png'); right.rename(boundary / 'next_first_source.png')
        item = {'previous_segment': previous['index'], 'next_segment': following['index'],
                'previous_source_frame': end, 'next_source_frame': start,
                'previous_pin': previous['valid_frames'] - 1, 'next_pin': 0,
                'directory': str(boundary.relative_to(task)).replace('\\', '/'),
                'target_reference_status': 'pending_repaint',
                'targets_needed': ['prev_last_target.png', 'next_first_target.png'],
                'instruction': 'Repaint each source frame in its own pose using the same target identities/outfits/props/light. Raw frames are not edited references.'}
        boundaries.append(item)
        previous['required_boundary_references'].append({'role': 'outgoing_last_valid_frame', 'pin': item['previous_pin'], 'target_status': 'pending_repaint'})
        following['required_boundary_references'].append({'role': 'incoming_frame_zero', 'pin': 0, 'target_status': 'pending_repaint'})
        write(boundary / 'reference_plan.json', item)
    manifest = {'version': 1, 'fps': FPS, 'normalized_video': info['normalized_video'], 'master_audio': info['master_audio'],
                'normalized_total_frames': info['normalized_video']['frames'],
                'retained_total_frames': rows[-1]['end_frame_exclusive'],
                'discarded_tail_frames': info['normalized_video']['frames'] - rows[-1]['end_frame_exclusive'],
                'frame_policy': 'ceil_legal_tail_pad_trim', 'confirmed_cut_frames': cuts,
                'cut_review_supplied': decisions is not None, 'segments': rows, 'forced_boundaries': boundaries,
                'coverage': 'All normalized source frames exactly once; temporary cloned tail padding is excluded from output',
                'final_assembly': 'Concatenate retained video ranges; mux master audio once, trimmed to retained_total_frames/24 seconds.',
                'target_images_generated': False, 'render_quality_verified': False}
    write(task / 'preprocess.json', manifest)
    print(f'Prepared {len(rows)} segments; {len(boundaries)} continuous seams need TWO repainted boundary frames each.')


def assemble(task, renders, output):
    manifest = read(task / 'preprocess.json')
    scan_info = read(task / 'scan.json')
    verify_scan(task, scan_info)
    if manifest['normalized_video'] != scan_info['normalized_video'] or manifest['master_audio'] != scan_info['master_audio']:
        raise ValueError('Manifest and frozen scan media do not match.')
    rows = manifest['segments']
    expected = plan(manifest['normalized_total_frames'], manifest['confirmed_cut_frames'])
    if len(rows) != len(expected) or any(any(row[k] != other[k] for k in other) for row, other in zip(rows, expected)):
        raise ValueError('Segment content ranges were modified; re-prepare a reviewed plan.')
    if len(renders) != len(rows) or output.exists():
        raise ValueError('Provide one render per segment and a new output path.')
    command = []
    for path, row in zip(renders, rows):
        if count_frames(path) not in (row['valid_frames'], row['render_frames']):
            raise ValueError('A render must have either the exact content length or the full padded model length.')
        command += ['-i', path]
    filters = [f'[{i}:v]trim=end_frame={row["valid_frames"]},setpts=PTS-STARTPTS[v{i}]' for i, row in enumerate(rows)]
    filters.append(''.join(f'[v{i}]' for i in range(len(rows))) + f'concat=n={len(rows)}:v=1:a=0[v]')
    if manifest['master_audio']:
        command += ['-i', task / manifest['master_audio']['file']]
    command += ['-filter_complex', ';'.join(filters), '-map', '[v]']
    if manifest['master_audio']:
        command += ['-map', f'{len(rows)}:a:0', '-af',
                    f'atrim=end_sample={rows[-1]["end_frame_exclusive"]*2000},asetpts=N/SR/TB',
                    '-c:a', 'aac', '-b:a', '192k']
    else:
        command += ['-an']
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(*command, '-c:v', 'libx264', '-crf', '16', '-pix_fmt', 'yuv420p', '-video_track_timescale', '24000', output)
    if count_frames(output) != rows[-1]['end_frame_exclusive']:
        raise ValueError('Assembly does not match the retained source prefix.')
    print('Assembled all normalized frames; temporary tail padding removed; master audio muxed once.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('scan'); p.add_argument('video', type=Path); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--scene-threshold', type=float, default=10)
    p = sub.add_parser('prepare'); p.add_argument('task', type=Path); p.add_argument('--cuts', type=Path)
    p.add_argument('--pad-source', action='store_true', help='Materialize cloned tail frames for an unadapted official graph; default is unpadded input for native_tail_pad_trim_v1.')
    p = sub.add_parser('assemble'); p.add_argument('task', type=Path); p.add_argument('--renders', type=Path, nargs='+', required=True)
    p.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
            raise ValueError('Install FFmpeg and FFprobe before running preprocessing.')
        if args.command == 'scan':
            if not math.isfinite(args.scene_threshold) or not 0 <= args.scene_threshold <= 100:
                raise ValueError('scene-threshold must be in 0..100.')
            scan(args.video, args.output, args.scene_threshold)
        elif args.command == 'prepare':
            prepare(args.task, args.cuts, args.pad_source)
        else:
            assemble(args.task, args.renders, args.output)
    except (OSError, ValueError, KeyError, StopIteration, TypeError) as exc:
        print('Preprocessing stopped: ' + str(exc))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
