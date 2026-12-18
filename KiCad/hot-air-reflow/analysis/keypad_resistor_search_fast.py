"""DEPRECATED: use keypad_resistor_search_opt.py."""
import itertools

Vcc = 3.3
VALUES = [5.1, 10, 20, 100, 200]
LSB = Vcc / 4095
TIGHT_MV = 50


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
    return min(gaps), min(gaps) / LSB


def by_part_count(max_n=4):
    bucket = {n: [] for n in range(1, max_n + 1)}
    for n in range(1, max_n + 1):
        for t in itertools.product(VALUES, repeat=n):
            bucket[n].append((round(sum(t), 3), t))
    return bucket


def pullup_by_count():
    bucket = {1: [], 2: []}
    for t in itertools.product(VALUES, repeat=1):
        bucket[1].append((round(sum(t), 3), ("ser", t)))
    for t in itertools.product(VALUES, repeat=2):
        bucket[2].append((round(sum(t), 3), ("ser", t)))
    for a in VALUES:
        for b in VALUES:
            s = round((a * b) / (a + b), 3)
            bucket[2].append((s, ("par", (a, b))))
    # dedupe per count
    for k in bucket:
        d = {}
        for s, meta in bucket[k]:
            d[s] = meta
        bucket[k] = [(s, d[s]) for s in sorted(d)]
    return bucket


def partitions(total, slots=5):
    if slots == 1:
        if total >= 1:
            yield (total,)
        return
    for i in range(1, total - slots + 2):
        for rest in partitions(total - i, slots - 1):
            yield (i,) + rest


def fmt_pull(meta):
    if meta[0] == "ser":
        return "+".join(f"{x}k" for x in meta[1])
    a, b = meta[1]
    return f"{a}k // {b}k"


def main():
    ser = by_part_count(4)
    pull = pullup_by_count()
    best = {}

    for total in range(5, 12):
        for part in partitions(total, 5):
            pn, k1n, k2n, k3n, k4n = part
            if pn > 2 or max(k1n, k2n, k3n, k4n) > 4:
                continue
            pull_opts = pull[pn] if pn <= 2 else []
            o1 = ser[k1n]
            o2 = ser[k2n]
            o3 = ser[k3n]
            o4 = ser[k4n]
            for (rp, pmeta), a, b, c, d in itertools.product(
                pull_opts, o1, o2, o3, o4
            ):
                paths = [a[0], b[0], c[0], d[0]]
                a_sc = score(rp, paths)
                if not a_sc:
                    continue
                mg, lsb = a_sc
                rec = (mg, lsb, total, rp, pmeta, paths, part, (a, b, c, d))
                if total not in best or mg > best[total][0]:
                    best[total] = rec

    print("Inventory (kOhm):", VALUES)
    print("Topology: 4 keys, pressed -> path Rk to GND; pull-up Rp to 3V3\n")

    for n in sorted(best):
        mg, lsb, total, rp, pmeta, paths, part, keys = best[n]
        flag = "  <<界線偏緊，請依 UI 校準>>" if mg * 1000 < TIGHT_MV else ""
        print(f"--- {total} 顆 --- 最小間距 {mg*1000:.2f} mV ({lsb:.0f} LSB){flag}")
        print(f"  Rp={rp}k ({fmt_pull(pmeta)}), 配置 {part}")
        pn, k1n, k2n, k3n, k4n = part
        for i, (kn, (s, tup)) in enumerate(
            zip((k1n, k2n, k3n, k4n), keys), 1
        ):
            print(f"  K{i}: {s}k = {'+'.join(map(str,tup))}k ({kn} pcs)")

    pick = min(best.keys())
    mg, lsb, total, rp, pmeta, paths, part, keys = best[pick]
    print(f"\n【採用】最少 {total} 顆；間距 {mg*1000:.1f} mV ({lsb:.0f} LSB)")
    print("Rp", rp, "k", fmt_pull(pmeta))
    for i, p in enumerate(paths, 1):
        print(f"  K{i} -> {p} k")

    # show best gap overall if user allows more resistors
    best_gap = max(best.values(), key=lambda x: x[0])
    if best_gap[2] > pick:
        mg, lsb, total = best_gap[0], best_gap[1], best_gap[2]
        print(f"\n【若可多加顆數】{total} 顆時間距最大 {mg*1000:.1f} mV")

    tight = mg * 1000 < TIGHT_MV if pick == best_gap[2] else True
    if all(best[n][0] * 1000 < TIGHT_MV for n in best):
        print("\n結論: 在手邊阻值下，所有可行方案的判斷界線都 < 50 mV，必須做 UI 校準。")


if __name__ == "__main__":
    main()