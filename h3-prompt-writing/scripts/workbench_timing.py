"""Check MiniMax H3 workshop segment durations at 24 fps."""
import argparse
import math
from fractions import Fraction


def _aligned(n):
    return 5 + 17 * math.ceil((max(5, n) - 5) / 17)


def _guides(size, guides):
    if guides is None:
        guides = [0] + [22] * (size - 1)
    if not 1 <= size <= 256 or len(guides) != size or guides[0] != 0:
        raise ValueError("Provide 1..256 segments with one guide each, starting with 0")
    if any(type(g) is not int or g not in (0, 5, 22, 39, 56) for g in guides):
        raise ValueError("Invalid guide; use 0, 5, 22, 39 or 56 frames")
    return list(guides)


def plan(values, seconds=False, net=False, guides=None):
    guides = _guides(len(values), guides)
    cursor = previous = 0
    for i, (value, guide) in enumerate(zip(values, guides), 1):
        if not math.isfinite(value) or value <= 0 or (not seconds and value != int(value)):
            raise ValueError(f"Invalid duration at segment {i}")
        raw = value * (24 if seconds else 1) + (guide if net else 0)
        frames = _aligned(math.floor(raw + 0.5))
        if frames > 3592 or (guide and guide >= min(previous, frames)):
            raise ValueError(f"Invalid frames or guide at segment {i}")
        cursor += frames - guide
        previous = frames
        yield frames, guide, frames - guide, cursor


def cumulative(values, seconds=False, guides=None, min_net=None):
    """Flexible cumulative targets only. Preserve minimum net frames, then cover the total."""
    guides = _guides(len(values), guides)
    minimum = [1] * len(values) if min_net is None else min_net
    if len(minimum) != len(values) or any(type(n) is not int or n < 1 for n in minimum):
        raise ValueError("Specify one positive minimum in net frames per segment")
    targets = [Fraction(str(v)) * (24 if seconds else 1) for v in values]
    if any(t <= prev or (not seconds and t.denominator != 1)
           for prev, t in zip([0] + targets, targets)):
        raise ValueError("Use increasing positive cumulative endpoints (integer frames or --seconds)")
    # Each fill must also accommodate the NEXT guide. Beyond these lower bounds
    # every segment can take an independent integer number of 17-frame steps.
    base = [_aligned(max(g + n, next_g + 1))
            for g, n, next_g in zip(guides, minimum, guides[1:] + [0])]
    if max(base) > 3592:
        raise ValueError("Minimum duration or guide cannot fit in a segment")
    capacity = [(3592 - b) // 17 for b in base]
    lowest = sum(base) - sum(guides)
    required = max(0, math.ceil((targets[-1] - lowest) / 17))
    remaining = sum(capacity)
    if required > remaining:
        raise ValueError("Total exceeds available windows; revise the segment plan")
    fills, cursor = [], 0
    for t, b, g, available in zip(targets, base, guides, capacity):
        remaining -= available
        ideal = round((t - cursor - (b - g)) / 17)
        steps = max(0, required - remaining, min(ideal, available, required))
        fills.append(b + 17 * steps)
        cursor += fills[-1] - g
        required -= steps
    return list(plan(fills, guides=guides))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("values", nargs="+", type=float)
    parser.add_argument("--seconds", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--net", action="store_true", help="Values exclude guides (round each segment up)")
    mode.add_argument("--targets", action="store_true", help="Flexible cumulative net endpoints; cover total")
    parser.add_argument("--min-net", nargs="+", type=int, help="Minimum net FRAMES per window with --targets")
    parser.add_argument("--guides", nargs="+", type=int)
    try:
        args = parser.parse_args()
        if args.targets:
            rows = cumulative(args.values, args.seconds, args.guides, args.min_net)
        elif args.min_net is not None:
            parser.error("--min-net requires --targets")
        else:
            rows = list(plan(args.values, args.seconds, args.net, args.guides))
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
    print("frames seconds guide net_frames net_seconds total_frames total_seconds")
    for f, g, n, t in rows:
        print(f, f"{f/24:.3f}", g, n, f"{n/24:.3f}", t, f"{t/24:.3f}")
    if args.targets:
        print("cumulative_delta_frames", *(f"{row[3]-v*(24 if args.seconds else 1):+.3f}"
                                            for row, v in zip(rows, args.values)))
