"""Dump STM32F103C8Tx symbol units and pins from the KiCad library."""
from pathlib import Path

LIB = Path(r"D:\KiCad\9.0\share\kicad\symbols\MCU_ST_STM32F1.kicad_sym")
text = LIB.read_text(encoding="utf-8")


def find_symbol(name: str) -> str:
    key = f'(symbol "{name}"'
    i = text.find(key)
    if i < 0:
        raise SystemExit(f"missing {name}")
    # match parens
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                return text[i : j + 1]
    raise SystemExit("unbalanced")


def top_forms(body: str):
    """Yield (head, inner) of forms at depth 1 inside the outer symbol form."""
    assert body[0] == "("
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


parent = find_symbol("STM32F103C_8-B_Tx")
child = find_symbol("STM32F103C8Tx")
print("CHILD LEN", len(child))
print("--- child heads ---")
for form in top_forms(child):
    head = form.split()[0].lstrip("(")
    if head == "symbol":
        name = form.split('"')[1]
        print(" unit", name, "len", len(form))
    elif head == "property":
        parts = form.split('"')
        print(" prop", parts[1], "=", parts[3][:80] if len(parts) > 3 else "")
    else:
        print(" ", head)

print("--- parent units ---")
for form in top_forms(parent):
    head = form.split()[0].lstrip("(")
    if head == "symbol":
        name = form.split('"')[1]
        print(" unit", name, "len", len(form))
    elif head == "property":
        parts = form.split('"')
        if parts[1] in ("Reference", "Value", "Footprint", "Datasheet", "ki_fp_filters"):
            print(" prop", parts[1], "=", parts[3][:120])
    elif head not in ("pin_names", "pin_numbers"):
        print(" ", head)

print("--- pins ---")
# pins live inside units
for form in top_forms(parent):
    head = form.split()[0].lstrip("(")
    if head != "symbol":
        continue
    uname = form.split('"')[1]
    for inner in top_forms(form):
        ih = inner.split()[0].lstrip("(")
        if ih == "pin":
            # (pin TYPE SHAPE (at x y ang) (length n) (name "N" ...) (number "P" ...))
            toks = inner.split()
            ptype = toks[1]
            # name and number
            name = inner.split('(name "')[1].split('"')[0]
            number = inner.split('(number "')[1].split('"')[0]
            at = inner.split("(at ")[1].split(")")[0]
            print(f"{uname} pin {number:>3} {ptype:<12} {name:<28} at {at}")
