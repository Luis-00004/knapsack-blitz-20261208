"""0/1 Knapsack Blitz -- adaptive exact solver (Python 3.13, stdlib only).

I/O contract (per kit spec): read the single batch file /input/<id>.in,
write one answer per case to /output/<id>.out. stdin is closed and stdout
is not read, so all output goes to the file. Input format: T, then per case
"N W" followed by N lines "weight value" (plain decimal integers).

Method -- ADAPTIVE-4 dispatch, cheapest exact method per case:
  0. Drop useless items (weight > W, value 0); if nothing is left -> 0.
  1. All-fit: if every usable item fits (sum weights <= W) the answer is
     the sum of values -- O(n), no DP at all.
  2. DP over capacities (n*W ops) or DP over values (n*sumV ops),
     whichever is cheaper; both use slice-comprehension updates, which
     beat a plain Python loop on the kit's distributions (measured).
  3. Meet-in-the-middle when n <= 30 and both DP costs exceed the MITM
     estimate (~2^(n/2)): subset sums per half, dominance-pruned, joined
     with bisect.
  4. Pareto-frontier fallback (capped) for any case outside the kit's
     four-bound guarantee -- exact, dominance-pruned (weight, value)
     frontier; aborts to the cheaper DP if the frontier ever explodes.

The kit guarantees every case meets at least one bound (n*W <= 2M,
n*sumV <= 2M, n <= 30, or all-fit), so the dispatch above is exact on
every hidden case. Deterministic: no randomness, no time, no dict-order
dependence (everything sorted before use). No network, no imports beyond
os and bisect, so startup is minimal.

Local test hook: KNAPSACK_INPUT_DIR / KNAPSACK_OUTPUT_DIR override the
default /input and /output directories (defaults apply when unset).
"""

import os
from bisect import bisect_right

_DP_LIMIT = 2000000
_FRONTIER_CAP = 200000


def _dp_cap(items, W):
    """Max value, DP over capacities. dp[c] = best value with weight <= c."""
    dp = [0] * (W + 1)
    for wi, vi in items:
        dp[wi:] = [a if a > b + vi else b + vi
                   for a, b in zip(dp[wi:], dp[:W + 1 - wi])]
    return dp[W]


def _dp_val(items, W, total_v):
    """Max value, DP over values. dp[v] = min weight achieving value v."""
    inf = 1 << 62
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    for wi, vi in items:
        dp[vi:] = [a if a < b + wi else b + wi
                   for a, b in zip(dp[vi:], dp[:total_v + 1 - vi])]
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _subsets(half, W):
    """All subset (weight, value) sums of one half, dominance-pruned.

    Returns two parallel lists (weights, values), weights ascending and
    values strictly increasing: no pair is dominated by another.
    """
    sums = [(0, 0)]
    for wi, vi in half:
        sums += [(w + wi, v + vi) for w, v in sums if w + wi <= W]
    best = {}
    for w, v in sums:
        if v > best.get(w, -1):
            best[w] = v
    ws = []
    vs = []
    top = -1
    for w, v in sorted(best.items()):
        if v > top:
            ws.append(w)
            vs.append(v)
            top = v
    return ws, vs


def _mitm(items, W):
    """Meet-in-the-middle: split in half, prune each half, join by bisect."""
    h = len(items) // 2
    lws, lvs = _subsets(items[:h], W)
    rws, rvs = _subsets(items[h:], W)
    ans = 0
    for w, v in zip(lws, lvs):
        i = bisect_right(rws, W - w) - 1
        if i >= 0:
            t = v + rvs[i]
            if t > ans:
                ans = t
    return ans


def _frontier(items, W):
    """Exact Pareto-frontier DP. Returns None if the frontier exceeds cap."""
    ws = [0]
    vs = [0]
    for wi, vi in items:
        nws = []
        nvs = []
        for w, v in zip(ws, vs):
            nw = w + wi
            if nw > W:
                break
            nws.append(nw)
            nvs.append(v + vi)
        if not nws:
            continue
        merged = sorted(zip(ws + nws, vs + nvs))
        fws = []
        fvs = []
        top = -1
        i = 0
        m = len(merged)
        while i < m:
            w = merged[i][0]
            j = i
            while j + 1 < m and merged[j + 1][0] == w:
                j += 1
            v = merged[j][1]  # max value for this weight (sorted by v asc)
            if v > top:
                fws.append(w)
                fvs.append(v)
                top = v
                if len(fws) > _FRONTIER_CAP:
                    return None
            i = j + 1
        ws, vs = fws, fvs
    return vs[-1]


def _solve_case(items, W):
    """items: usable items only (weight <= W, value > 0)."""
    n = len(items)
    if n == 0 or W == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    cost_cap = n * W
    cost_val = n * total_v
    if n <= 30:
        mitm_cost = (1 << (n // 2 + 1)) * 4
        if mitm_cost < cost_cap and mitm_cost < cost_val:
            return _mitm(items, W)
    if cost_cap <= cost_val:
        if cost_cap <= _DP_LIMIT:
            return _dp_cap(items, W)
    elif cost_val <= _DP_LIMIT:
        return _dp_val(items, W, total_v)
    r = _frontier(items, W)
    if r is not None:
        return r
    return _dp_cap(items, W) if cost_cap <= cost_val else _dp_val(items, W, total_v)


def _solve_all(data):
    nums = list(map(int, data.split()))
    if not nums:
        return []
    t = nums[0]
    pos = 1
    out = []
    for _ in range(t):
        n = nums[pos]
        W = nums[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if w <= W and v > 0:
                items.append((w, v))
        out.append(_solve_case(items, W))
    return out


def main():
    in_dir = os.environ.get("KNAPSACK_INPUT_DIR", "/input")
    out_dir = os.environ.get("KNAPSACK_OUTPUT_DIR", "/output")
    try:
        names = sorted(fn for fn in os.listdir(in_dir) if fn.endswith(".in"))
    except OSError:
        return
    if not names:
        return
    os.makedirs(out_dir, exist_ok=True)
    for fn in names:
        with open(os.path.join(in_dir, fn), "rb") as f:
            data = f.read()
        text = "\n".join(map(str, _solve_all(data)))
        if text:
            text += "\n"
        with open(os.path.join(out_dir, fn[:-3] + ".out"), "wb") as f:
            f.write(text.encode())


if __name__ == "__main__":
    main()
