"""Export confirmed contiguous units from a local, zero-origin source. No inference."""
import argparse
from bisect import bisect_left
from decimal import Decimal
import json
from pathlib import Path
import subprocess


def probe(path, *args):
    raw = subprocess.check_output(["ffprobe", "-v", "error", *args, "-of", "json", str(path)])
    return json.loads(raw)


def export(src, out, start, cuts, end):
    src = src.resolve(strict=True)
    if not src.is_file() or out.exists() or out.is_symlink():
        raise ValueError("Expected a local input file and a new output directory")
    data = probe(src, "-show_streams", "-show_format")
    tracks = [s for s in data["streams"] if s["codec_type"] in ("video", "audio")]
    audio = any(s["codec_type"] == "audio" for s in tracks)
    if len(tracks) != 1 + int(audio) or not any(s["codec_type"] == "video" for s in tracks):
        raise ValueError("Need one video and at most one audio track")
    if any(Decimal(s.get("start_time", "NaN")) != 0 for s in tracks):
        raise ValueError("Check stream offsets manually")
    duration = Decimal(data["format"]["duration"])
    end = duration if end is None else end
    times = [start, *cuts, end]
    if (not all(t.is_finite() for t in times) or start < 0 or end > duration
            or any(x >= y for x, y in zip(times, times[1:]))):
        raise ValueError("Boundaries must increase strictly within the source")
    pts = [Decimal(f["best_effort_timestamp_time"]) for f in probe(
        src, "-select_streams", "v:0", "-show_frames",
        "-show_entries", "frame=best_effort_timestamp_time")["frames"]]
    if not pts or pts[0] != 0 or any(x >= y for x, y in zip(pts, pts[1:])) or duration <= pts[-1]:
        raise ValueError("Ambiguous frame timestamps")
    indexes = [bisect_left(pts, t) for t in times]
    if any(x == y for x, y in zip(indexes, indexes[1:])):
        raise ValueError("At least one unit contains no video frame")
    edges = [pts[i] if i < len(pts) else end for i in indexes]
    out.mkdir()
    rows = []
    for n, (lo, hi) in enumerate(zip(indexes, indexes[1:])):
        left, right = edges[n:n+2]
        dest = out / f"unit-{n+1:03}.mp4"
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-i", str(src),
               "-map", "0:v:0", "-vf", f"trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS",
               "-fps_mode", "passthrough", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p"]
        if audio:
            cmd += ["-map", "0:a:0", "-af", f"atrim=start={left:f}:end={right:f},asetpts=PTS-STARTPTS",
                    "-c:a", "aac", "-b:a", "192k"]
        subprocess.run(cmd + [str(dest)], check=True)
        result = probe(dest, "-count_frames", "-show_streams", "-show_format")
        counts = {s["codec_type"]: int(s.get("nb_read_frames", 0)) for s in result["streams"]}
        if counts.get("video") != hi - lo or bool(counts.get("audio")) != audio:
            raise ValueError(f"Check frame count or audio coverage: {dest}")
        rows.append(dict(file=dest.name, requested_seconds=list(map(str, times[n:n+2])),
                         source_seconds=[str(left), str(right)], frames=[lo, hi],
                         decoded=counts, output_seconds=result["format"]["duration"]))
    with (out / "units.json").open("x", encoding="utf-8") as fp:
        json.dump(dict(source=src.name, units=rows), fp, ensure_ascii=False, indent=2)
    print(out / "units.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--start", type=Decimal, default=Decimal(0))
    p.add_argument("--cuts", type=Decimal, nargs="+", default=[])
    p.add_argument("--end", type=Decimal)
    try:
        export(**vars(p.parse_args()))
    except (ValueError, ArithmeticError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))
