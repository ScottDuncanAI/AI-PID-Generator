# Visual review sign-off

Open every close-up below at full size and look for each of these:

- A line, signal or label sits on, under or along something it is not part of
- A signal line runs along or through a process line, or vanishes into one
- A line, signal or arrow ends in empty space or leads nowhere a reader can follow
- A valve stem or actuator is missing, broken, or drawn as an arrow instead of a line
- A fitting (reducer, strainer, valve) sits inside an equipment symbol
- A label is hidden, clipped, or too far from what it names
- A line runs unrealistically close to equipment it does not connect to
- Instruments or valves are crowded so that it is unclear what belongs to what
- An arrangement no plant would build (a relief valve upside down, a drain pointing up)

Then set its `verdict:` to `clean`, or to `defects:` and what is wrong. Fix defects in the model and build again; a close-up that changes goes back to `pending`. `python -m pidgen signoff <out>` must pass before the set is delivered.

## PID-101-D8-C6.png
hash: 7b8648432161e76f
verdict: clean

## PID-101-D6-C4.png
hash: e614232e991a6917
verdict: clean

## PID-101-D4-C2.png
hash: 99481a7a681b61b1
verdict: clean

## PID-101-B8-A6.png
hash: c6a65fe9e7091351
verdict: clean

## PID-101-B6-A4.png
hash: 2dbc78cf7a7ef660
verdict: clean

## PID-101-B4-A2.png
hash: 8e622ff5d25c9870
verdict: clean
