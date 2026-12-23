#!/usr/bin/env python3
"""Inspect explicit event pairs on two local clips. No similarity score, no inferred match."""
import argparse
import html
import json
import math
from pathlib import Path
import subprocess
import sys
from sample_frames import extract, file_digest

def frame(manifest, requested):
    # Same nearest-frame tie break as sample_frames.choose_frames.
    return min(manifest["evidence"], key=lambda e:
               (abs(e["range_s"][0]-requested), e["decoder_index"]))

def entry(manifest,t,side):
    ev = frame(manifest,t)
    observed = ev["range_s"][0]
    return dict(requested_s=t,relative_s=observed,pts_s=ev["pts_s"],
                decoder_index=ev["decoder_index"],delta_s=observed-t,
                image=side+"/"+ev["asset"]["path"],sha256=ev["asset"]["sha256"])

def page(result):
    head = """<!doctype html><html lang="zh"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'">
<title>事件对照 · 待复核</title><style>
body{background:#121922;color:#eaf0f8;font:16px system-ui;margin:3vw}section{display:flex;gap:2%}
figure{width:49%;margin:0}img{width:100%;height:58vh;object-fit:contain;background:#0b1015}
small{color:#afd8df}h2{border-top:1px solid #415464;padding-top:1rem}</style>
<h1>原片 / 成片 · 事件对照</h1><p>左原片，右成片。选择图像查看源尺寸。时间为秒，非相似度结论。</p>"""
    parts = [head]
    for i,pair in enumerate(result["pairs"],1):
        parts.append(f"<h2>#{i} · 待复核</h2><section>")
        for key,label in [("reference","原片"),("result","成片")]:
            e = pair[key]
            url = html.escape(e["image"],quote=True)
            parts.append(f'<figure><a href="{url}"><img src="{url}" alt="{label}"></a>'
                         f'<figcaption>{label} · 帧 {e["decoder_index"]} · 实际 {e["relative_s"]:.6f}<br>'
                         f'<small>请求 {e["requested_s"]:.6f} · 源 PTS {e["pts_s"]:.6f}</small></figcaption></figure>')
        parts.append("</section>")
    return "".join(parts)+"</html>\n"

def compare(reference, result, pairs, guide, output):
    if not 1 <= len(pairs) <= 118 or not all(
            math.isfinite(t) and t >= 0 for pair in pairs for t in pair):
        raise ValueError("Use 1 to 118 finite nonnegative time pairs")
    if guide not in (0,5,22,39,56):
        raise ValueError("Unknown guide count")
    if not reference.is_file() or not result.is_file():
        raise ValueError("Two local inputs required")
    if output.exists():
        raise ValueError("Use a new output directory")
    start = file_digest(reference),file_digest(result)
    output.mkdir(parents=True,exist_ok=False)
    a = extract(reference,output/"reference",[x for x,_ in pairs])
    b = extract(result,output/"result",[y+guide/24 for _,y in pairs])
    if (a["source_sha256"],b["source_sha256"]) != start or (file_digest(reference),file_digest(result)) != start:
        raise ValueError("Input changed; do not use these frames")
    data = dict(reference_sha256=a["source_sha256"],result_sha256=b["source_sha256"],
                raw_segment_guide_frames=guide,
                pairs=[dict(reference=entry(a,x,"reference"),result=entry(b,y+guide/24,"result"),
                            target_input_s=y) for x,y in pairs],
                visual_content_reviewed=False,audio_content_reviewed=False,
                notes="Explicit user/analyst anchors; not semantic verification. Both manifests include extra boundary frames.")
    (output/"index.html").write_text(page(data),encoding="utf-8",newline="\n")
    # Commit marker last: no pairs.json means output is incomplete.
    with (output/"pairs.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write("\n")
    return data

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path)
    p.add_argument("result",type=Path)
    p.add_argument("--pair",nargs=2,type=float,action="append",required=True,metavar=("SOURCE_S","TARGET_S"))
    p.add_argument("--raw-segment-guide",type=int,choices=(0,5,22,39,56),default=0,
                   help="Only for a raw 24fps H3 segment whose target times exclude its guide")
    p.add_argument("--output",type=Path,required=True)
    args = p.parse_args()
    try:
        data = compare(args.reference,args.result,args.pair,args.raw_segment_guide,args.output)
    except (OSError,ValueError,subprocess.SubprocessError) as err:
        print(f"Comparison failed ({type(err).__name__}); check file access, times, FFmpeg, output. Discard incomplete batch.",file=sys.stderr)
        return 1
    print(f'{len(data["pairs"])} pairs ready for inspection. No review or scoring performed.')
    return 0

if __name__=="__main__":
    sys.exit(main())
