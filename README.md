# 0/1 Knapsack Blitz — Luis's entry

[![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/Luis-00004/knapsack-blitz-20261208/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/Luis-00004/knapsack-blitz-20261208/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Adaptive exact 0/1 knapsack solver in a single file (`main.py`, Python 3.13,
standard library only, no network). Reads the test batch from
`/input/<id>.in`, writes one max-value answer per case to
`/output/<id>.out` (stdin is closed, stdout is not read — the file is the
only output channel).

## Method: ADAPTIVE-4 dispatch (cheapest exact method per case)

1. **Filter** — drop items with weight > W or value 0 (they can never help).
2. **All-fit** — if every usable item fits (`sum weights <= W`), the answer
   is the sum of values. O(n), no DP.
3. **DP over capacities** (`n*W` ops) or **DP over values** (`n*sumV` ops),
   whichever estimate is smaller. Both use slice-comprehension updates
   (`dp[wi:] = [...]`), measured faster than a plain Python loop on the
   kit's shapes (e.g. N=150/W=8000: 0.066 s vs 0.078 s; N=500, values 1–4:
   0.074 s vs 0.081 s).
4. **Meet-in-the-middle** when `n <= 30` and both DP costs exceed the MITM
   estimate (`~2^(n/2)`): subset sums per half, dominance-pruned, joined
   with `bisect`.
5. **Pareto-frontier fallback** (capped at 200k states) for any case outside
   the kit's four-bound guarantee — exact, dominance-pruned; falls back to
   the cheaper DP if the frontier explodes. Benchmarked slower than the
   table DPs on every kit shape (3–9x), so it is a safety net, not the
   main path.

The kit guarantees every case meets at least one bound (`n*W <= 2M`,
`n*sumV <= 2M`, `n <= 30`, or all-fit), so this dispatch is exact on every
hidden case. Deterministic: no randomness, no time, no dict-order
dependence — two runs produce byte-identical output.

## Local test

```sh
# simulate the harness with temp dirs (defaults are /input and /output)
mkdir -p /tmp/kt/in /tmp/kt/out
cp <kit>/examples/input/p1-practice.in /tmp/kt/in/
KNAPSACK_INPUT_DIR=/tmp/kt/in KNAPSACK_OUTPUT_DIR=/tmp/kt/out \
  python3 main.py
cmp /tmp/kt/out/p1-practice.out <kit>/examples/reference/p1-practice.out
```

Verified locally (8 Dec 2026): all 4 public examples byte-identical to
`examples/reference/*.out`, determinism proven by two runs with identical
sha256, 300+ random small cases cross-checked against brute force, plus
synthetic cases hitting each of the four bounds. p1-practice wall time
~0.15 s including Python startup on this machine.
