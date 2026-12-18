"""
Resistor keypad search — streaming, bounded (~few M iterations).
Topology: pull-up to 3V3, keys parallel paths to GND when pressed.
"""

from __future__ import annotations

import itertools
import sys
import time

Vcc = 3.3
VALUES = [5.1, 10, 20, 100, 200]
LSB = Vcc / 4095
MAX_PARTS = 10
MAX_SEG_PER_KEY = 2  # 3+ segments -> tens of M iterations; ladder separate
TIGHT_MV = 50.0
PROGRESS_EVERY = 250_000


def v_node(mask: int, rp: float, paths: list[float]) -> float:
    if mask == 0:
        return Vcc
    inv = sum(1.0 / paths[k - 1] for k in range(1, 5) if mask & (1 << (k - 1)))
    return Vcc * (1.0 / inv) / (rp + 1.0 / inv)


def score(rp: float, paths: list[float]) -> tuple[float, float] | None:
    vals = [v_node(m, rp, paths) for m in range(16)]
    if len(set(vals)) < 16:
        return None
    s = sorted(vals)
    mg = min(s[i + 1] - s[i] for i in range(15))
    return mg, mg / LSB


def bucket_series(max_n: int) -> dict[int, list[tuple[float, tuple[float, ...]]]]:
    out: dict[int, list[tuple[float, tuple[float, ...]]]] = {n: [] for n in range(1, max_n + 1)}
    seen: dict[int, set[float]] = {n: set() for n in range(1, max_n + 1)}
    for n in range(1, max_n + 1):
        for t in itertools.product(VALUES, repeat=n):
            s = round(sum(t), 4)
            if s in seen[n]:
                continue
            seen[n].add(s)
            out[n].append((s, t))
    return out


def bucket_pull() -> dict[int, list[tuple[float, tuple]]]:
    out: dict[int, list[tuple[float, tuple]]] = {1: [], 2: []}
    seen: set[float] = set()
    for v in VALUES:
        if v not in seen:
            seen.add(v)
            out[1].append((v, ("ser", (v,))))
    for t in itertools.product(VALUES, repeat=2):
        s = round(sum(t), 4)
        if s not in seen:
            seen.add(s)
            out[2].append((s, ("ser", t)))
    for a in VALUES:
        for b in VALUES:
            s = round((a * b) / (a + b), 4)
            if s not in seen:
                seen.add(s)
                out[2].append((s, ("par", (a, b))))
    return out


def partitions(total: int, slots: int = 5):
    if slots == 1:
        if total >= 1:
            yield (total,)
        return
    for i in range(1, total - slots + 2):
        for rest in partitions(total - i, slots - 1):
            yield (i,) + rest


def fmt_parts(meta: tuple) -> str:
    if meta[0] == "ser":
        return "+".join(f"{x}k" for x in meta[1])
    a, b = meta[1]
    return f"{a}k//{b}k"


def search_parallel(series, pull) -> tuple[dict[int, dict], int]:
    best_by_n: dict[int, dict] = {}
    iters = 0

    for total in range(5, MAX_PARTS + 1):
        best_gap = -1.0
        best_rec = None

        for part in partitions(total, 5):
            pn, k1n, k2n, k3n, k4n = part
            if pn > 2 or max(k1n, k2n, k3n, k4n) > MAX_SEG_PER_KEY:
                continue

            pull_opts = pull.get(pn, [])
            buckets = (series[k1n], series[k2n], series[k3n], series[k4n])

            for (rp, pmeta), o1, o2, o3, o4 in itertools.product(
                pull_opts, *buckets
            ):
                iters += 1
                if iters % PROGRESS_EVERY == 0:
                    print(f"  ... {iters:,} combos", file=sys.stderr)

                paths = [o1[0], o2[0], o3[0], o4[0]]
                sc = score(rp, paths)
                if sc is None:
                    continue
                mg, lsb = sc
                if mg > best_gap:
                    best_gap = mg
                    best_rec = {
                        "n": total,
                        "mg_v": mg,
                        "lsb": lsb,
                        "rp": rp,
                        "pmeta": pmeta,
                        "part": part,
                        "paths": paths,
                        "keys": (o1, o2, o3, o4),
                    }

        if best_rec:
            best_by_n[total] = best_rec

    return best_by_n, iters


def search_ladder(series, pull) -> dict[int, dict]:
    """1R+2R+3R+4R equal segment ladder (10 branch + pull)."""
    out: dict[int, dict] = {}
    for n_base in range(1, MAX_SEG_PER_KEY + 1):
        for (rv, rsegs) in series[n_base]:
            paths = [rv, 2 * rv, 3 * rv, 4 * rv]
            for pn in (1, 2):
                for rp, pmeta in pull[pn]:
                    sc = score(rp, paths)
                    if not sc:
                        continue
                    total = 10 + pn
                    mg, lsb = sc
                    prev = out.get(total)
                    if prev is None or mg > prev["mg_v"]:
                        out[total] = {
                            "n": total,
                            "mg_v": mg,
                            "lsb": lsb,
                            "rp": rp,
                            "pmeta": pmeta,
                            "part": (pn, n_base, n_base, n_base, n_base),
                            "paths": paths,
                            "keys": "ladder",
                            "base_R": rv,
                        }
    return out


def merge(a: dict, b: dict) -> dict:
    for k, v in b.items():
        if k not in a or v["mg_v"] > a[k]["mg_v"]:
            a[k] = v
    return a


def main() -> None:
    t0 = time.perf_counter()
    series = bucket_series(MAX_SEG_PER_KEY)
    pull = bucket_pull()

    best, iters = search_parallel(series, pull)
    best = merge(best, search_ladder(series, pull))
    dt = time.perf_counter() - t0

    print(f"Inventory kOhm: {VALUES}")
    print(f"Done in {dt:.1f}s, {iters:,} parallel combos (max {MAX_SEG_PER_KEY} seg/key)\n")

    for n in sorted(best):
        rec = best[n]
        flag = " [tight]" if rec["mg_v"] * 1000 < TIGHT_MV else ""
        print(f"--- {n} parts --- gap {rec['mg_v'] * 1000:.2f} mV ({rec['lsb']:.0f} LSB){flag}")
        if rec.get("keys") == "ladder":
            print(f"  1-4x ladder base R={rec['base_R']}k, Rp={rec['rp']}k ({fmt_parts(rec['pmeta'])})")
            continue
        pn, k1n, k2n, k3n, k4n = rec["part"]
        print(f"  Rp={rec['rp']}k ({fmt_parts(rec['pmeta'])}), split {rec['part']}")
        for i, (kn, (oh, segs)) in enumerate(zip((k1n, k2n, k3n, k4n), rec["keys"]), 1):
            print(f"  K{i}: {oh}k = {'+'.join(map(str, segs))}k ({kn} pc)")

    pick_n = min(best)
    print(f"\nFewest parts: n={pick_n}, gap={best[pick_n]['mg_v'] * 1000:.1f} mV")
    bg = max(best, key=lambda k: best[k]["mg_v"])
    if bg != pick_n:
        print(f"Best gap: n={bg}, gap={best[bg]['mg_v'] * 1000:.1f} mV")


if __name__ == "__main__":
    main()