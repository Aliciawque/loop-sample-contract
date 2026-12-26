"""Audit one cyclic numerical waypoint track and its delivered sample range."""
import argparse
import json
import math
from pathlib import Path
import sys

def unique(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("duplicate JSON field")
    return out

def load(path):
    if not path.is_file():
        raise ValueError("expected a regular input file")
    with path.open("rb") as file:
        raw = file.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("input exceeds 2 MB")
    doc = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    if type(doc) is not dict or set(doc) != {"samples"} or type(doc["samples"]) is not list:
        raise ValueError("expected an object with a samples list")
    if not 1 <= len(doc["samples"]) <= 20000:
        raise ValueError("expected 1–20000 samples")
    out = []
    for i, row in enumerate(doc["samples"], 1):
        if type(row) is not list or len(row) != 4 or type(row[0]) is not int:
            raise ValueError(f"sample {i}: expected [integer frame, x, y, z]")
        if abs(row[0]) > 10**9 or not all(type(x) in (int,float) and -1e30 <= x <= 1e30 for x in row[1:]):
            raise ValueError(f"sample {i}: invalid frame or non-finite/out-of-range coordinate")
        if out and row[0] != out[-1][0] + 1:
            raise ValueError(f"sample {i}: frames must be consecutive and increasing")
        out.append((row[0], tuple(row[1:])))
    return out

def limit(value):
    val = float(value)
    if not math.isfinite(val) or val < 0:
        raise argparse.ArgumentTypeError("expected a finite nonnegative tolerance")
    return val

def audit(witness, delivered, pos, vel, delivery_tol):
    if len(witness) < 4:
        raise ValueError("witness requires at least four samples including closure proof frame")
    first, close = witness[0][0], witness[-1][0]
    points = [p for _, p in witness]
    target = dict(witness[:-1])
    actual = dict(delivered)
    missing = sorted(target.keys() - actual.keys())
    extra = sorted(actual.keys() - target.keys())
    distances = {frame: math.dist(point, actual[frame]) for frame, point in target.items() if frame in actual}
    bad = [frame for frame, delta in distances.items() if delta > delivery_tol]
    # Second-order estimates using signed local differences. Subtract first,
    # rather than combining absolute coordinates with large shared offsets.
    outgoing = tuple((3*(b-a) - (c-b))/2 for a,b,c in zip(*points[:3]))
    incoming = tuple((3*(c-b) - (b-a))/2 for a,b,c in zip(*points[-3:]))
    gap = math.dist(points[0], points[-1])
    speed_gap = math.dist(incoming, outgoing)
    closure = gap <= pos
    velocity = speed_gap <= vel
    delivery = not (missing or extra or bad)
    return {
        "pass": closure and velocity and delivery,
        "witness_start_frame": first,
        "witness_closure_frame": close,
        "expected_delivered_count": len(target),
        "delivered_count": len(actual),
        "closure_pass": closure,
        "closure_gap": gap,
        "position_tolerance": pos,
        "velocity_pass": velocity,
        "velocity_gap_per_frame": speed_gap,
        "velocity_tolerance_per_frame": vel,
        "incoming_velocity": incoming,
        "outgoing_velocity": outgoing,
        "delivery_pass": delivery,
        "delivery_tolerance": delivery_tol,
        "closure_frame_delivered": close in actual,
        "missing_frames": missing,
        "unexpected_frames": extra,
        "mismatching_frames": bad,
        "max_delivered_delta": max(distances.values(), default=None),
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("witness", type=Path)
    parser.add_argument("delivery", type=Path)
    parser.add_argument("--position-tolerance", required=True, type=limit)
    parser.add_argument("--velocity-tolerance", required=True, type=limit)
    parser.add_argument("--delivery-tolerance", type=limit)
    args = parser.parse_args(argv)
    try:
        position = args.position_tolerance
        delivery_tol = position if args.delivery_tolerance is None else args.delivery_tolerance
        report = audit(load(args.witness), load(args.delivery), position, args.velocity_tolerance, delivery_tol)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(not report["pass"])

if __name__ == "__main__":
    raise SystemExit(main())
