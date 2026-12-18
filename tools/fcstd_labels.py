import zipfile
import re

z = zipfile.ZipFile(r"E:\hot-air-reflow\FreeCAD\hot-air-reflow.FCStd")
t = z.read("Document.xml").decode("utf-8", errors="replace")
labels = re.findall(r'Label="([^"]+)"', t)
print("Labels:", sorted(set(labels)))
# Area strings in properties
areas = re.findall(r"Area[^<]{0,80}", t)
print("Area snippets:", len(areas))
for a in areas[:20]:
    print(a[:120])