"""Estimate 304 heat extraction from airflow from PLAN + user plate."""
import math

rho_ss = 8000
cp_ss = 500
# airflow
V_dot = 120 / 3600  # m3/s total
rho_cold = 1.2
mdot = rho_cold * V_dot
cp_air = 1005
P_total = 800

# --- Wetted area budget (mm -> m), from PLAN + not assembled note
parts = []

def add(name, area_m2, note=""):
    parts.append((name, area_m2, note))

# User: one 15x15 cm plate 1mm, both sides? back sees hot plenum
add("plate_upper back", 0.15**2, "user 15x15; PLAN was 180")
add("plate_lower back", 0.15**2, "symmetric")

# Ducts internal wetted (perimeter * length), 304 assumed
def rect_duct(h, w, L, name):
    # 4 walls inside, approx 2*(h+w)*L if thin
    return 2 * (h + w) * L

add("supply 2x", 2 * rect_duct(0.03, 0.06, 0.4, "sup"), "30x60 L0.4")
add("return main", rect_duct(0.03, 0.14, 0.5, "ret"), "30x140 L0.5")
add("side returns x3", 3 * rect_duct(0.03, 0.13, 0.15, "side"), "130x30 L~150 guess")
add("Y legs 2x", 2 * math.pi * 0.0255 * 0.3, "51mm dia L~0.3")
add("chamber liner guess", 2 * (0.18 * 0.18 + 4 * 0.18 * 0.06), "180 cube-ish open front")

A_total = sum(a for _, a, _ in parts)
print("=== Wetted area budget (PLAN + estimates) ===")
for n, a, note in parts:
    print(f"{n:22s} {a*1e4:7.1f} cm2  ({note})")
print(f"{'TOTAL':22s} {A_total*1e4:7.1f} cm2 = {A_total:.3f} m2")

# Thermal mass
t_ss = 0.001  # 1 mm plates; ducts thicker ~1mm effective
m_eff = rho_ss * A_total * 0.0015  # avg 1.5mm equivalent
C_tot = m_eff * cp_ss
print(f"\nEffective metal mass ~{m_eff:.2f} kg, C ~ {C_tot:.0f} J/K")

def Q_conv(h, T_air, T_m):
    return h * A_total * max(T_air - T_m, 0)

print("\n=== Instant Q to metal (W) at T_air, T_metal ===")
for Ta, Tm in [(80, 25), (150, 60), (200, 120), (250, 200)]:
    for h in (15, 30, 50):
        q = Q_conv(h, Ta, Tm)
        frac = 100 * q / P_total
        print(f"  Ta={Ta:3d} Tm={Tm:3d} h={h:2d} -> Q={q:5.0f} W ({frac:4.1f}% of 800W)")

# simple transient: uniform T_m, supply T_air from heater, no storage in air
h = 30
dt = 1.0
T_m = 25.0
T_air = 25.0
P_loss_shell = 50
print("\n=== Cold start ramp (h=30, shell loss 50W, T_air tracks heater lump) ===")
for t in range(1, 121):
    Q = Q_conv(h, T_air, T_m)
    dT_air = (P_total - Q - P_loss_shell) / (mdot * cp_air) * dt
    dT_m = Q / C_tot * dt
    T_air += dT_air
    T_m += dT_m
    if t in (1, 3, 5, 10, 30, 60, 120):
        print(f"  t={t:3d}s Q_metal={Q:5.0f}W T_air={T_air:5.0f} T_metal={T_m:5.0f} ({100*Q/P_total:.0f}% power)")