"""Hunt max min-gap for parallel keypad; streaming, random + local hill."""
import itertools
import random
import sys

Vcc = 3.3
VALUES = [5.1, 10, 20, 100, 200]
TARGET_MV = 100.0
LSB = Vcc / 4095
MAX_PARTS = 16
MAX_SEG = 3
RANDOM_TRIALS = 40000
SEED = 42


def v_node(mask, rp, paths):
    if mask == 0:
        return Vcc
    inv = sum(1 / paths[k - 1] for k in range(1, 5) if mask & (1 << (k - 1)))
    return Vcc * (1 / inv) / (rp + 1 / inv)


def min_gap(rp, paths):
    vals = [v_node(m, rp, paths) for m in range(16)]
    if len(set(vals)) < 16:
        return None
    s = sorted(vals)
    return min(s[i + 1] - s[i] for i in range(15))


def build_series_buckets():
    b = {1: list(VALUES)}
    seen = set(VALUES)
    for n in (2, 3):
        opts = []
        for t in itertools.product(VALUES, repeat=n):
            s = round(sum(t), 4)
            if s not in seen:
                seen.add(s)
                opts.append((s, t, n))
        b[n] = opts
    return b


def pull_opts():
    o = [(v, (v,), 1) for v in VALUES]
    for t in itertools.product(VALUES, repeat=2):
        o.append((round(sum(t), 4), t, 2))
    for a in VALUES:
        for b in VALUES:
            o.append((round(a * b / (a + b), 4), ("par", a, b), 2))
    return o


def pick_path(rng, buckets, max_seg):
    n = rng.randint(1, max_seg)
    if n == 1:
        v = buckets[1][rng.randrange(len(buckets[1]))]
        return v, 1
    opts = buckets.get(n, [])
    s, t, seg = opts[rng.randrange(len(opts))]
    return s, seg


def main():
    rng = random.Random(SEED)
    buckets = build_series_buckets()
    pulls = pull_opts()

    best = (-1.0, 0, None)
    hit = []

    for trial in range(RANDOM_TRIALS):
        pr = pulls[rng.randrange(len(pulls))]
        rp, _, pn = pr
        paths = []
        parts = pn
        for _ in range(4):
            if parts >= MAX_PARTS:
                break
            s, k = pick_path(rng, {1: buckets[1], 2: buckets[2], 3: buckets[3]}, min(MAX_SEG, MAX_PARTS - parts))
            paths.append(s)
            parts += k
        if len(paths) < 4:
            continue
        mg = min_gap(rp, paths)
        if mg is None:
            continue
        if mg > best[0]:
            best = (mg, parts, (rp, list(paths)))
        if mg * 1000 >= TARGET_MV:
            hit.append((mg, parts, rp, paths))

    # small exhaustive: many-part with 2-seg keys only, up to 12 parts
    series2 = [s for s, t, n in buckets[2]]
    series3 = [s for s, t, n in buckets[3]]
    for rp, _, pn in pulls:
        for p in itertools.product(
            VALUES, VALUES, VALUES, VALUES
        ):  # 5^4 = 625
            mg = min_gap(rp, list(p))
            if mg and mg > best[0]:
                best = (mg, 4 + pn, (rp, list(p)))

    for rp, _, pn in pulls:
        if pn != 2:
            continue
        for a in series2:
            for b, c, d in itertools.product(VALUES, repeat=3):
                for pos in range(4):
                    p = [b, c, d]
                    p.insert(pos, a)
                    mg = min_gap(rp, p)
                    if mg and mg > best[0]:
                        best = (mg, 2 + 3 + 2, (rp, p))

    print(f"Target min gap: {TARGET_MV} mV")
    print(f"Random trials: {RANDOM_TRIALS}, configs with gap>={TARGET_MV} mV: {len(hit)}")
    if best[2]:
        rp, paths = best[2]
        print(
            f"Best found: {best[0]*1000:.2f} mV ({best[0]/LSB:.0f} LSB), ~{best[1]} parts"
        )
        print(f"  Rp={rp}k, paths kOhm={paths}")
    if hit:
        h = max(hit, key=lambda x: x[0])
        print(f"Sample >=100mV: gap={h[0]*1000:.1f}mV parts={h[1]} Rp={h[2]} paths={h[3]}")


if __name__ == "__main__":
    main()