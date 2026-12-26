# Loop Sample Contract

Audit one uniformly sampled 3D waypoint track before shipping a loop. It separates
three checks: does the independently retained proof sample close the loop, do
estimated endpoint velocities agree, and did the actual exported track omit
the closure proof sample while preserving every intended delivery sample?

Python 3.10+, standard library only. Files are read-only and there is no network.

    python3 loop_sample_contract.py examples/witness.json examples/delivery.json --position-tolerance 0 --velocity-tolerance 0
    python3 -B -m unittest discover -s tests -v

Each JSON file has one `samples` array of `[integer_frame, x, y, z]` rows.
Export both from the same coordinate space and units with preserved frame IDs.
The witness needs at least four consecutive frames, including the next cycle's
first pose as the final proof frame. The delivery must have the same consecutive
frames except for that final frame (for example, witness 1–49 and delivery 1–48).
A static track is valid; matching values alone never excuse an extra frame ID.

- Position and delivery tolerance are Euclidean distances in the track's units.
  Delivery defaults to the position tolerance, with an optional override.
- Velocity tolerance is distance between two signed 3D velocity vectors in
  units per frame, not a difference in speeds. A side uses its three nearest
  frames and a one-sided second-order finite difference. A coarse sample of
  a curved but smooth path can still show a finite estimate discrepancy.
- For the CLI's exit status, 0 means all three checks passed, 1 means a reported
  mismatch, and 2 means invalid input.
- The example deliberately has a large interior step. It illustrates the scope:
  these checks describe only the seam and membership, not the quality of the
  rest of the animation.

This does not inspect interpolation between samples, parse .blend or .hip files,
sample rotations/skeletons, evaluate lighting or media timing, inspect rendered
frames, or guarantee a perceptually seamless loop. Export or sample the actual
delivery separately; copying the witness is not an independent check.
