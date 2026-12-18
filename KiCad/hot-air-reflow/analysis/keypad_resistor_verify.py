"""Lightweight verify: recommended 6-8pc keypad network (no large search)."""

Vcc = 3.3
LSB = Vcc / 4095

# Pull-up: 5.1k // 5.1k -> 2.55k (2 pcs)
RP = 2.55
# Branch kOhm to GND when key k pressed
PATHS = [5.1, 10.2, 20.0, 40.0]  # 10.2=5.1+5.1, 40=20+20


def v_adc(mask: int) -> float:
    if mask == 0:
        return Vcc
    inv = sum(1.0 / PATHS[k - 1] for k in range(1, 5) if mask & (1 << (k - 1)))
    req = 1.0 / inv
    return Vcc * req / (RP + req)


def main() -> None:
    vals = [(m, v_adc(m)) for m in range(16)]
    n_unique = len({v for _, v in vals})
    ordered = sorted(vals, key=lambda x: x[1])
    gaps = [ordered[i + 1][1] - ordered[i][1] for i in range(15)]
    mg = min(gaps)

    print("Recommended (8 resistors from stock):")
    print("  Pull-up: 5.1k // 5.1k to 3V3")
    print("  K1: 5.1k  K2: 5.1k+5.1k  K3: 20k  K4: 20k+20k")
    print(f"  16 unique voltages: {n_unique == 16}")
    print(f"  Min gap: {mg * 1000:.2f} mV ({mg / LSB:.0f} LSB)")
    if mg * 1000 < 50:
        print("  UI calibration still recommended.")


if __name__ == "__main__":
    main()