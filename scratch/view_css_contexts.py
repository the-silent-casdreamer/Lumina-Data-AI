import os

css_path = "c:/Users/NIÑOS/Downloads/Lumina-Data-AI/Lumina-Data-AI/static/css/styles.css"
targets = ["#f8fafc", "#f1f5f9", "#e2e8f0", "#f8fbff", "#dbeafe", "blue", "slate"]

if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        for idx, line in enumerate(lines):
            for t in targets:
                if t in line.lower():
                    # print line and 2 lines above/below
                    print(f"--- MATCH {t} at line {idx+1} ---")
                    start = max(0, idx - 2)
                    end = min(len(lines), idx + 3)
                    for i in range(start, end):
                        marker = "=>" if i == idx else "  "
                        print(f"{marker} {i+1}: {lines[i].strip()}")
