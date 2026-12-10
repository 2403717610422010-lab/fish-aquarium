import os
import re
import pandas as pd

med_root = os.path.join("data", "raw", "dataset4_medaid", "extracted", "MedAID_WP2_ImprovingZootechnicalPerformance_RawData")
rtf_path = os.path.join(med_root, "MedAID_WP2_ImprovingZootechnicalPerformance_RawData_README.rtf")

with open(rtf_path, "r", encoding="latin-1", errors="replace") as f:
    s = f.read()

out = []
skip = 0
i = 0
stack = []
skip_groups = (
    "fonttbl", "colortbl", "stylesheet", "info", "pict", "object", "shp",
    "header", "footer", "listtable", "listoverridetable", "rsidtbl",
    "mmathPr", "latentstyles", "datastore", "themedata", "colorschememapping"
)
while i < len(s):
    c = s[i]
    if c == "{":
        stack.append(skip)
        if s[i:i+2] == "{\\*" or any(s.startswith("{\\" + k, i) for k in skip_groups):
            skip += 1
        i += 1
    elif c == "}":
        if stack:
            skip = stack.pop()
        i += 1
    elif c == "\\":
        if i + 1 < len(s) and s[i+1] in "\\{}":
            if skip == 0:
                out.append(s[i+1])
            i += 2
        elif i + 1 < len(s) and s[i+1] == "'":
            if skip == 0:
                try:
                    out.append(bytes.fromhex(s[i+2:i+4]).decode("latin-1"))
                except Exception:
                    pass
            i += 4
        else:
            m = re.match(r"\\[a-zA-Z]+-?\d* ?", s[i:])
            if m:
                kw = m.group(0)
                if skip == 0 and kw.startswith(("\\par", "\\line", "\\row")):
                    out.append("\n")
                elif skip == 0 and kw.startswith("\\tab"):
                    out.append("\t")
                i += len(kw)
            else:
                i += 2
    else:
        if skip == 0 and c not in "\r\n":
            out.append(c)
        i += 1

txt = re.sub(r"\n{3,}", "\n\n", "".join(out)).strip()
with open(os.path.join(med_root, "README_extracted.txt"), "w", encoding="utf-8") as f:
    f.write(txt)
print("=== MEDAID README TEXT (length =", len(txt), ") ===")
print(txt[:8000])

print("\n=== MEDAID WEIGHT / SOMATIC UNIQUE MEASURES ===")
for dirpath, _, filenames in os.walk(med_root):
    for fn in sorted(filenames):
        if fn.endswith(".xlsx") and any(k in fn for k in ["weight", "somatic"]):
            p = os.path.join(dirpath, fn)
            df = pd.read_excel(p)
            if "measure" in df.columns:
                print(fn, "-> measures:", df["measure"].dropna().unique().tolist(), "| shape:", df.shape)
