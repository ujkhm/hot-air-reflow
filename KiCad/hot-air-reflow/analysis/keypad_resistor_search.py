# DEPRECATED: append() on millions of rows -> huge RAM. Use keypad_resistor_search_opt.py
import itertools
from functools import lru_cache

Vcc = 3.3
VALUES = [5.1, 10, 20, 100, 200]
LSB = Vcc / 4095


def v_node(mask, rp, paths):
    if mask == 0:
        return Vcc
    inv = sum(1 / paths[k - 1] for k in range(1, 5) if mask & (1 << (k - 1)))
    req = 1 / inv
    return Vcc * req / (rp + req)


def score(rp, paths):
    vals = [v_node(m, rp, paths) for m in range(16)]
    if len(set(vals)) < 16:
        return None
    s = sorted(vals)
    gaps = [s[i + 1] - s[i] for i in range(15)]
    return min(gaps), min(gaps) / LSB, vals, s, gaps


@lru_cache(maxsize=None)
def series_values(max_parts: int):
    out = []
    for n in range(1, max_parts + 1):
        for tup in itertools.product(VALUES, repeat=n):
            out.append((n, sum(tup), tup))
    return tuple(out)


def pullup_values():
    # up to 2 resistors: series or parallel
    opts = []
    for n, s, tup in series_values(2):
        opts.append((n, s, ("ser",) + tup))
    for (n1, s1, t1), (n2, s2, t2) in itertools.product(series_values(1), series_values(1)):
        eff = (s1 * s2) / (s1 + s2)
        opts.append((n1 + n2, eff, ("par",) + t1 + t2))
    # dedupe by effective R
    best = {}
    for n, s, meta in opts:
        if s not in best or n < best[s][0]:
            best[s] = (n, s, meta)
    return list(best.values())


def assign_paths_single():
    """Each key: 1..3 resistors in series only (minimize total)."""
    paths = []
    for n1, s1, t1 in series_values(3):
        paths.append((n1, s1, t1))
    return paths


def main():
    # --- 5 resistors: 4x1-part branch + 1-part pull-up ---
    best_by_count = {}
    for rp_n, rp, _ in pullup_values():
        if rp_n > 2:
            continue
        for r1, r2, r3, r4 in itertools.product(VALUES, repeat=4):
            total = 4 + rp_n
            a = score(rp, [r1, r2, r3, r4])
            if not a:
                continue
            mg = a[0]
            rec = (mg, a[1], total, rp, (r1, r2, r3, r4), rp_n)
            if total not in best_by_count or mg > best_by_count[total][0]:
                best_by_count[total] = rec

    print("=== best per total resistor count (4 branches + pull-up, each branch 1x) ===")
    for total in sorted(best_by_count):
        mg, lsb, _, rp, rs, rpn = best_by_count[total]
        print(f"  n={total}: min_gap={mg*1000:.2f}mV ({lsb:.0f}LSB) Rp={rp:.2f}k R=[{rs}]")

    # --- allow branch multi-resistor but cap total n <= 11 ---
    path_opts = assign_paths_single()
    pull_opts = [x for x in pullup_values() if x[0] <= 2]

    global_best = []
    for (pn, rp, pmeta), k1, k2, k3, k4 in itertools.product(
        pull_opts, path_opts, path_opts, path_opts, path_opts
    ):
        total = pn + k1[0] + k2[0] + k3[0] + k4[0]
        if total > 11:
            continue
        paths = [k1[1], k2[1], k3[1], k4[1]]
        a = score(rp, paths)
        if not a:
            continue
        global_best.append((a[0], a[1], total, rp, paths, pn, pmeta, (k1, k2, k3, k4)))

    global_best.sort(key=lambda x: (x[2], -x[0]))

    print("\n=== Pareto front (min count, max gap), series branches only ===")
    seen = {}
    for row in global_best:
        n = row[2]
        if n not in seen:
            seen[n] = row
        elif row[0] > seen[n][0]:
            seen[n] = row
    for n in sorted(seen):
        mg, lsb, total, rp, paths, pn, pmeta, keys = seen[n]
        print(f"  n={n}: gap={mg*1000:.2f}mV ({lsb:.0f}LSB) Rp={rp:.2f}k({pn}pcs) paths={paths}k")
        for i, (pc, pv, pt) in enumerate(keys, 1):
            print(f"      K{i}: {pv}k = {'+'.join(map(str, pt))}k x{pc}")

    # overall winner
    if global_best:
        row = min(global_best, key=lambda x: (x[2], -x[0]))
        mg, lsb = row[0], row[1]
        print(f"\n=== OVERALL (min resistors first): n={row[2]} gap={mg*1000:.2f}mV ({lsb:.0f}LSB) ===")
        if mg * 1000 < 50:
            print("WARNING: min gap < 50mV — rely on UI calibration")

    # classic equal 1-2-3-4R for available R only
    print("\n=== equal 1R-4R ladder (same value) ===")
    for R in VALUES:
        a = score(R, [R, 2 * R, 3 * R, 4 * R])
        if a:
            extra_par = ""
            a2 = score(R / 2, [R, 2 * R, 3 * R, 4 * R])
            if a2:
                extra_par = f" | +1 parallel pull => {a2[0]*1000:.1f}mV"
            print(f"  R={R}k: n=11 gap={a[0]*1000:.1f}mV ({a[1]:.0f}LSB){extra_par}")


if __name__ == "__main__":
    main()