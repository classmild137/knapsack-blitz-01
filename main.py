"""0/1 Knapsack Blitz -- exact solver, fastest wins.

Reads one batch of cases from /input/<id>.in and writes one optimal value
per case to /output/<id>.out. Python 3.13, standard library only, no
network, no files besides the batch.

Per case it picks the cheapest exact method for that case's own shape:

  * every usable item fits -> their total value (one pass, no DP);
  * capacity DP over W, packed SWAR: one big int holds one lane per
    weight, each lane the best value (+1) of a subset weighing at most
    that much -- so every lane stays reachable and no masking is needed;
  * value DP over the total value, packed SWAR the same way, each lane
    the least weight reaching that value;
  * meet in the middle for n <= 30 when both DPs would be huge.

The SWAR max/min of two packed lanes uses the guard-bit trick: with the
top bit of every lane kept free, (b | guard) - a sets the guard exactly
where b >= a, and that bit expanded to a full-lane mask selects the
winner lane by lane. No per-cell Python loop runs anywhere.
"""

import os
import sys
from bisect import bisect_right


def _repunit(lanes, b):
    """1 in the low bit of each of `lanes` lanes of `b` bits."""
    r = 1
    step = 1
    while step < lanes:
        r |= r << (step * b)
        step <<= 1
    return r & ((1 << (lanes * b)) - 1)


def _cap_dp(items, W, tv):
    """Capacity DP with "weight at most w" semantics: lane w holds the
    best value (+1) of a subset weighing at most w. Every lane is >= 1
    (the empty set), so no unreachable-lane masking is needed; the
    answer is simply the top lane."""
    lanes = W + 1
    b = (tv + 1).bit_length() + 1
    ones = (1 << b) - 1
    rep = _repunit(lanes, b)
    mask = (rep << b) - rep
    guard = rep << (b - 1)
    gb = b - 1
    dp = rep  # every lane: value 0 is reachable (stored as 1)
    repw_cache = {}
    for w, v in items:
        repw = repw_cache.get(w)
        if repw is None:
            # repunit with lanes [0, w) zeroed: adding v then leaves the
            # lanes below w at 0, where max() keeps dp's own values.
            repw = (rep >> (w * b)) << (w * b)
            repw_cache[w] = repw
        cand = ((dp << (w * b)) & mask) + v * repw
        d = (cand | guard) - dp
        sel = ((d & guard) >> gb) * ones
        dp = (cand & sel) | (dp & ~sel)
    return (dp >> (W * b)) - 1


def _val_dp(items, W, tw):
    """Value DP. Lanes are values 0..tv, each the least weight + 1;
    INF (2**(b-1)-1) means unreachable, so every lane stays guard-free."""
    tv = 0
    for _, v in items:
        tv += v
    lanes = tv + 1
    b = (tw + 2).bit_length() + 1
    ones = (1 << b) - 1
    rep = _repunit(lanes, b)
    mask = (rep << b) - rep
    guard = rep << (b - 1)
    inf = (1 << (b - 1)) - 1
    infrep = rep * inf
    dp = infrep & ~ones | 1  # lane 0: weight 0 (stored as 1), rest INF
    lowinf = {}
    for w, v in items:
        li = lowinf.get(v)
        if li is None:
            li = ((1 << (v * b)) - 1) // ones * inf  # INF in lanes [0, v)
            lowinf[v] = li
        sh = ((dp << (v * b)) & mask) | li
        # lanes whose predecessor was unreachable hold INF: adding w to
        # them would overflow the guard, so put INF back after the add.
        # (sh + rep) sets the guard exactly on INF lanes.
        bad = (((sh + rep) & guard) >> (b - 1)) * ones
        cand = (sh + w * rep) & ~bad
        cand |= infrep & bad
        # lane-wise min(dp, cand): guard of (cand | guard) - dp is set
        # exactly where cand >= dp, so those lanes keep dp.
        d = (cand | guard) - dp
        sel = ((d & guard) >> (b - 1)) * ones
        dp = (dp & sel) | (cand & ~sel)
    # Largest value whose stored lane is at most W + 1: the guard of
    # ((W + 1) * rep | guard) - dp is set exactly on those lanes
    # (INF lanes are above W + 1, lane 0 always qualifies).
    u = (((W + 1) * rep) | guard) - dp
    return ((u & guard).bit_length() - b) // b


def _subsets(items, W):
    """Pareto-optimal (weight, value) pairs of one half, weight-sorted.

    Each pair packs into one int -- weight in the high bits, value in
    the low 40 (a half holds at most 15 items of value <= 10**9, so the
    value sum stays far below 2**40 and can never carry into the weight).
    Packed ints sort and compare as pairs, and one list holds both.
    """
    res = [0]
    for wi, vi in items:
        add = (wi << 40) | vi
        res += [x + add for x in res if (x >> 40) + wi <= W]
    res.sort()
    out = []
    best = -1
    for p in res:
        v = p & 0xFFFFFFFFFF
        if v > best:
            out.append(p)
            best = v
    return out


def _mitm(items, W):
    half = len(items) // 2
    left = _subsets(items[:half], W)
    right = _subsets(items[half:], W)
    rw = [p >> 40 for p in right]
    rv = [p & 0xFFFFFFFFFF for p in right]
    best = 0
    for p in left:
        i = bisect_right(rw, W - (p >> 40)) - 1
        if i >= 0:
            t = (p & 0xFFFFFFFFFF) + rv[i]
            if t > best:
                best = t
    return best


def _solve_case(items, W, tw, tv):
    """items: usable (w <= W) with v > 0; tw/tv their totals."""
    n = len(items)
    if n == 0:
        return 0
    if tw <= W:
        return tv
    cap_work = n * (W + 1) * ((tv + 1).bit_length() + 1)
    val_work = n * (tv + 1) * (tw.bit_length() + 1)
    if n <= 30 and cap_work > 60000000 and val_work > 60000000:
        return _mitm(items, W)
    if cap_work <= val_work:
        return _cap_dp(items, W, tv)
    return _val_dp(items, W, tw)


def solve(data):
    nums = list(map(int, data.split()))
    t = nums[0]
    i = 1
    out = []
    append = out.append
    for _ in range(t):
        n = nums[i]
        W = nums[i + 1]
        i += 2
        items = []
        tw = 0
        tv = 0
        for _ in range(n):
            w = nums[i]
            v = nums[i + 1]
            i += 2
            if w <= W and v:
                items.append((w, v))
                tw += w
                tv += v
        append(_solve_case(items, W, tw, tv))
    return ("\n".join(map(str, out)) + "\n").encode()


def main():
    # The harness mounts the batch at /input and takes answers from
    # /output; under its process driver those mounts are stand-in
    # directories named by MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR.
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if len(sys.argv) > 2:
        src, dst = sys.argv[1], sys.argv[2]
    elif len(sys.argv) > 1:
        src, dst = sys.argv[1], None
    else:
        try:
            names = sorted(os.listdir(input_dir))
        except OSError:
            names = []
        if names:
            src = os.path.join(input_dir, names[0])
            dst = None
        else:
            sys.stdout.buffer.write(solve(sys.stdin.buffer.read()))
            return
    with open(src, "rb") as f:
        data = f.read()
    blob = solve(data)
    if dst is None:
        base = os.path.basename(src)
        if base.endswith(".in"):
            base = base[:-3]
        dst = os.path.join(output_dir, base + ".out")
        os.makedirs(output_dir, exist_ok=True)
    with open(dst, "wb") as f:
        f.write(blob)


if __name__ == "__main__":
    main()
