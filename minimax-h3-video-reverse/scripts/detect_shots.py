#!/usr/bin/env python3
"""Suggest cut neighborhoods at decoded source PTS, without approving or deleting shots."""
import argparse
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

from sample_frames import frame_times, file_digest

def run(cmd):
    result = subprocess.run(cmd, capture_output=True, timeout=150, check=True)
    if result.stderr.strip():
        raise ValueError("Video scan reported decode errors")
    return result.stdout.decode("utf-8")

def scan(video):
    ffprobe, ffmpeg = shutil.which("ffprobe"), shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        raise ValueError("FFprobe and FFmpeg are required")
    if not video.is_file():
        raise ValueError("A local file is required")
    before = file_digest(video)
    opts = ["-v","error","-protocol_whitelist","file"]
    rows = json.loads(run([ffprobe, *opts, "-select_streams","V:0","-show_frames",
        "-show_entries","frame=best_effort_timestamp,best_effort_timestamp_time",
        "-of","json",str(video)]))["frames"]
    times = frame_times(rows)
    # Small per-frame luma and change measurements, not rendered evidence.
    filters = (r"scale=128:72,format=yuv420p,scdet,select=gte(scene\,0),"
               r"signalstats,metadata=mode=print:file=-")
    raw = run([ffmpeg, "-nostdin", *opts, "-copyts", "-i", str(video),
               "-map","0:V:0","-an","-vf",filters,"-f","null","-"])
    if before != file_digest(video):
        raise ValueError("Source changed during analysis")
    scores = []
    keys = ("lavfi.scene_score","lavfi.scd.mafd","lavfi.signalstats.YAVG")
    for line in raw.splitlines():
        if line.startswith("frame:"):
            m = re.match(r"frame:\s*(\d+)\s+pts:\s*(-?\d+)\s+",line)
            i = len(scores)
            if not m or i >= len(rows) or int(m[1]) != i or int(m[2]) != int(rows[i]["best_effort_timestamp"]):
                raise ValueError("Decoder frame/PTS mismatch")
            scores.append({})
        else:
            k,_,v = line.partition("=")
            if k in keys:
                if not scores or not math.isfinite(float(v)):
                    raise ValueError("Invalid frame measurement")
                scores[-1][k] = float(v)
    if len(scores) != len(rows):
        raise ValueError("Incomplete measurement coverage")
    return before,times,[tuple(row[k] for k in keys) for row in scores]

def suggest(times, stats, threshold):
    # Scene scores discount two equally sharp changes in a row. Recover a
    # probable return edge, including an insert lasting only one decoded frame.
    hits = {}
    for i in range(1,len(stats)):
        scene,mafd,y = stats[i]
        jump = y - stats[i-1][2]
        if scene >= threshold:
            hits[i] = ["scene"]
        elif abs(jump) >= 45:
            hits[i] = ["luma_jump"]
        elif i-1 in hits and mafd >= max(4,stats[i-1][1]*0.72) and "paired_edge" not in hits[i-1]:
            hits[i] = ["paired_edge"]
    index = list(hits)
    for left,right in zip(index,index[1:]):
        if times[right][2]-times[left][2] > .30:
            continue
        previous = stats[left-1][2]
        peak = stats[left][2]
        end = stats[right][2]
        possible_flash = (abs(peak-previous) >= 38 and abs(previous-end) <= 18
                          and (peak-previous)*(end-stats[right-1][2]) < 0)
        for i in (left,right):
            hits[i].append("possible_exposure_return" if possible_flash else "short_change")
    result = []
    for i,reason in hits.items():
        window = list(range(max(0,i-2),min(len(times),i+3)))
        result.append(dict(decoder_index=i,pts_s=times[i][1],relative_s=times[i][2],
            reason=sorted(set(reason)),scene_score=stats[i][0],mafd=stats[i][1],
            luma_delta=round(stats[i][2]-stats[i-1][2],3),
            review_indices=window,review_at_s=[times[j][2] for j in window],
            decision="unreviewed"))
    return result

def batches(candidates):
    # sample_frames adds first and last to every request.
    pending = set()
    for c in candidates:
        group = set(c["review_at_s"])
        if len(pending | group) > 118:
            yield sorted(pending)
            pending = set()
        pending.update(group)
    if pending:
        yield sorted(pending)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video",type=Path)
    parser.add_argument("--output",type=Path,required=True,help="New JSON file")
    parser.add_argument("--threshold",type=float,default=.30)
    args = parser.parse_args()
    if not 0 < args.threshold <= 1:
        parser.error("threshold must be in (0,1]")
    try:
        if args.output.exists():
            raise ValueError("Choose a new output file")
        digest,times,stats = scan(args.video.resolve())
        items = suggest(times,stats,args.threshold)
        payload = dict(source_sha256=digest,decoded_frames=len(times),time_origin_pts_s=times[0][1],
            last_frame_time_s=times[-1][2],threshold=args.threshold,candidates=items,
            sample_batches_s=list(batches(items)),visual_content_reviewed=False,
            audio_content_reviewed=False,notes="Relative to first decoded PTS. Review all boundaries, including short changes. Not a shot list.")
        with args.output.open("x",encoding="utf-8",newline="\n") as out:
            json.dump(payload,out,indent=2,allow_nan=False)
            out.write("\n")
        print(f"{len(items)} unreviewed candidates across {len(times)} decoded frames.")
    except (OSError,ValueError,KeyError,IndexError,TypeError,subprocess.SubprocessError) as err:
        print(f"Candidate scan failed ({type(err).__name__}); check input, clocks, filters and output. Use manual review.",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())
