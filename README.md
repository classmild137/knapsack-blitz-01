# knapsack-blitz-01

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/classmild137/knapsack-blitz-01/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/classmild137/knapsack-blitz-01/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Exact 0/1 knapsack solver, built from scratch for make.fun's "0/1 Knapsack Blitz: Fastest Solver Wins" bounty ($2 in USDC, free entry). It reads each test batch from `/input/<id>.in` and writes one optimal value per case to `/output/<id>.out`. Python 3.13, standard library only, no network.

## How it works

Per case it picks the cheapest exact method for that case's own shape:

- **All usable items fit** — the answer is their total value (one pass, no DP).
- **Capacity DP** — packed SWAR: one big int holds one lane per weight, each lane the best value (stored +1) of a subset weighing at most that much. The guard-bit trick takes the lane-wise max of two packed ints in a few big-int ops, so no per-cell Python loop runs anywhere.
- **Value DP** — the same SWAR packing the other way: one lane per value, each the least weight reaching it (INF = unreachable), used when the total value is the smaller dimension.
- **Meet in the middle** — for n ≤ 30 when both DPs would be huge; subsets pack into single ints (weight in the high bits, value in the low 40) and prune to the Pareto frontier.

Grade-local on the kit's dev examples: **100/100, 4/4 cases pass**. Local solve time for all four examples is ~19 ms in-process (the practice batch, 20 cases of N≈100 / W≈650, takes ~18 ms); the dev leaderboard's top bar is 51.2 ms, so this is competitive but not a guaranteed top-3 — the final ranking is timed on the graders' machines.

## Run it

```sh
python3 main.py <batch.in> <answers.out>
```

With no arguments it reads the single file in `/input` (or `$MAKEFUN_INPUT_DIR`) and writes to `/output` (or `$MAKEFUN_OUTPUT_DIR`), as the harness runs it.

---

<sub>Entered on [make.fun](https://make.fun/?ref=gilang-fr&utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
