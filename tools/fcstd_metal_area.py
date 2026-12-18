# Run: "C:\Program Files\FreeCAD 1.0\bin\freecadcmd.exe" E:\hot-air-reflow\tools\fcstd_metal_area.py
import FreeCAD as App

path = r"E:\hot-air-reflow\FreeCAD\hot-air-reflow.FCStd"
doc = App.openDocument(path)


def solid_of(obj):
    if obj.TypeId == "PartDesign::Body" and hasattr(obj, "Tip") and obj.Tip:
        sh = obj.Tip.Shape
    elif hasattr(obj, "Shape"):
        sh = obj.Shape
    else:
        return None
    if sh.isNull():
        return None
    return sh


rows = []
for obj in doc.Objects:
    if obj.TypeId not in ("PartDesign::Body", "Part::Feature"):
        continue
    sh = solid_of(obj)
    if not sh or sh.Solids == 0:
        continue
    vol = sh.Volume
    area = sh.Area
    bb = sh.BoundBox
    dim = f"{bb.XLength:.0f}x{bb.YLength:.0f}x{bb.ZLength:.0f} mm"
    label = getattr(obj, "Label", obj.Name)
    if vol > 5e9 or area > 5e7:  # skip corrupt / full-assembly phantom
        flag = "SKIP corrupt?"
    elif vol < 1:
        flag = "tiny"
    else:
        flag = "ok"
        rows.append((label, obj.Name, vol, area, dim, flag))
    print(f"  {label:10s} ({obj.Name}) vol={vol:.1f} mm3 area={area:.1f} mm2 bb={dim} [{flag}]")

rows.sort(key=lambda r: -r[3])
total_vol = sum(r[2] for r in rows)
total_area = sum(r[3] for r in rows)
# external airflow: use ~50% of area as wetted guess (plates one side, ducts inner only)
A_wet = total_area * 0.5 * 1e-6  # mm2 -> m2

rho, cp = 8000, 500
m = total_vol * 1e-9 * rho
C = m * cp
print("\n=== OK bodies only ===")
for r in rows:
    print(f"  {r[0]:10s} vol={r[2]*1e-6:8.2f} cm3  area={r[3]*1e-4:8.1f} cm2  {r[4]}")

print(f"\nSum: vol={total_vol*1e-6:.1f} cm3, m={m:.3f} kg, C={C:.0f} J/K")
print(f"Total area all faces: {total_area*1e-4:.1f} cm2 = {total_area*1e-6:.4f} m2")
print(f"Guess wetted (50% faces): {A_wet*1e4:.1f} cm2 = {A_wet:.4f} m2")

P = 800
V_dot = 120 / 3600
mdot = 1.2 * V_dot
cp_air = 1005

for label, A in [("wetted50", A_wet), ("allfaces", total_area * 1e-6)]:
    print(f"\n--- Q using A={label} ({A*1e4:.0f} cm2) ---")
    for Ta, Tm in [(80, 25), (150, 60), (200, 120)]:
        h = 30
        q = h * A * max(Ta - Tm, 0)
        print(f"  Ta={Ta} Tm={Tm} h=30 -> Q={q:5.0f} W ({100*q/P:.0f}% of 800W)")

if rows:
    h = 30
    C_tot = max(C, 1)
    Tm = 25.0
    T_air = 25.0
    P_loss = 50
    print("\nCold start (h=30, A=wetted50, single loop air node, 120s):")
    for t in range(1, 91):
        Q = h * A_wet * max(T_air - Tm, 0)
        T_air += (P - Q - P_loss) / (mdot * cp_air)
        Tm += Q / C_tot
        if t in (1, 5, 10, 30, 60, 90):
            print(f"  t={t:3d}s Q_metal={Q:5.0f}W ({100*Q/P:3.0f}%) T_air={T_air:5.0f} Tm={Tm:5.0f}")

App.closeDocument(doc.Name)