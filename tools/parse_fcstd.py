import zipfile
import re
import xml.etree.ElementTree as ET

path = r"E:\hot-air-reflow\FreeCAD\hot-air-reflow.FCStd"
z = zipfile.ZipFile(path)
xml = z.read("Document.xml")
root = ET.fromstring(xml)

def local(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag

objs = []
for o in root.iter():
    if local(o.tag) != "Object":
        continue
    name = o.get("name") or o.get("label")
    label = None
    for prop in o:
        if local(prop.tag) != "Property":
            continue
        if prop.get("name") == "Label":
            label = prop.text or (prop[0].text if len(prop) else None)
    objs.append((name, label))

print("Object count:", len(objs))
for name, label in objs:
    print(f"  {name!r}  Label={label!r}")

# Volume from Shape files? would need FreeCAD - list brp sizes as proxy
for n in sorted(z.namelist()):
    if n.endswith(".brp") or "Shape" in n:
        info = z.getinfo(n)
        print(f"  {n}: {info.file_size} bytes")