import numpy as np

P = 800.0
rho = 1.2
V_dot_half = (120 / 3600) / 2  # one 15x15 plate, m3/s
mdot = rho * V_dot_half
cp_air = 1005
cp_pl = 500
rho_ss = 8000
A_plate = 0.15**2
t_pl = 0.001
m_pl = rho_ss * A_plate * t_pl
C_pl = m_pl * cp_pl

n, d = 100, 0.005
A_open = n * np.pi * (d / 2) ** 2
print(f"mdot={mdot:.4f} kg/s, open={A_open*1e4:.2f} cm2, {100*A_open/A_plate:.1f}%")
print(f"v_hole={V_dot_half/A_open:.1f} m/s, C_plate={C_pl:.1f} J/K")

dt = 0.02
T_room = 25.0


def run(h, P_loss):
    hA = h * A_plate
    Ts = Tp = T_room
    Ts_hist = [Ts]
    for _ in range(int(15 / dt)):
        Q = hA * max(Ts - Tp, 0)
        dTs = (P - Q - P_loss) / (mdot * cp_air)
        dTp = Q / C_pl
        Ts += dTs * dt
        Tp += dTp * dt
        Ts_hist.append(Ts)
    d0 = (P - P_loss) / (mdot * cp_air)
    s1 = Ts_hist[int(1 / dt)] - Ts_hist[0]
    return d0, s1, Ts_hist[int(3 / dt)], Ts_hist[-1], Tp


print("\nh(W/m2K) loss(W) | dTs/dt max  | ~1s dTs | Ts@3s | Ts@15s | Tplate@15s")
for h in (20, 40, 80):
    for P_loss in (0, 50, 100):
        d0, s1, t3, t15, tpl = run(h, P_loss)
        print(
            f"{h:7d} {P_loss:6d} | {d0:8.1f} C/s | {s1:6.1f} | {t3:5.0f} | {t15:5.0f} | {tpl:5.0f}"
        )