"""Print pin numbers and properties for the symbols used on the minimum system."""
from pathlib import Path

SYM = Path(r"D:\KiCad\9.0\share\kicad\symbols")


def load(name):
    return (SYM / name).read_text(encoding="utf-8")


def extract(text, name):
    key = f'(symbol "{name}"'
    i = text.find(key)
    if i < 0:
        raise SystemExit(f"missing {name}")
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return text[i : j + 1]
    raise SystemExit("unbalanced")


def top_forms(body):
    depth = 0
    start = None
    for i, ch in enumerate(body):
        if ch == "(":
            depth += 1
            if depth == 2:
                start = i
        elif ch == ")":
            if depth == 2 and start is not None:
                yield body[start : i + 1]
                start = None
            depth -= 1


def walk(text, name, indent=0):
    body = extract(text, name)
    print(" " * indent + f"SYMBOL {name} len={len(body)}")
    for form in top_forms(body):
        head = form.split()[0].lstrip("(")
        if head == "extends":
            parent = form.split('"')[1]
            print(" " * indent + f"  extends {parent}")
        elif head == "property":
            parts = form.split('"')
            if parts[1] in ("Reference", "Value", "Footprint", "Datasheet"):
                print(" " * indent + f"  {parts[1]} = {parts[3][:140]}")
        elif head == "symbol":
            uname = form.split('"')[1]
            print(" " * indent + f"  unit {uname}")
            for inner in top_forms(form):
                ih = inner.split()[0].lstrip("(")
                if ih == "pin":
                    ptype = inner.split()[1]
                    pname = inner.split('(name "')[1].split('"')[0]
                    number = inner.split('(number "')[1].split('"')[0]
                    at = inner.split("(at ")[1].split(")")[0]
                    print(" " * indent + f"    pin {number:>4} {ptype:<12} {pname:<16} at {at}")


libs = {
    "Device.kicad_sym": ["R", "C", "Crystal", "LED", "Ferrite_Bead"],
    "Regulator_Linear.kicad_sym": ["AMS1117-3.3"],
    "Connector.kicad_sym": ["Conn_01x02", "Conn_01x04"],
    "Switch.kicad_sym": ["SW_Push"],
    "power.kicad_sym": ["+3V3", "+12V", "GND", "PWR_FLAG"],
}

for lib, names in libs.items():
    text = load(lib)
    print("\n====", lib)
    for n in names:
        try:
            walk(text, n)
        except SystemExit as e:
            print(" FAIL", n, e)
