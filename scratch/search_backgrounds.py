import os
import re

search_dir = "c:/Users/NIÑOS/Downloads/Lumina-Data-AI/Lumina-Data-AI"
css_path = os.path.join(search_dir, "static/css/styles.css")
templates_dir = os.path.join(search_dir, "templates")

print("--- CSS SEARCH ---")
if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
        for idx, line in enumerate(lines):
            if "background" in line or "bg-" in line:
                # print lines that contain color values like # or rgb or hsl or slate or blue
                if any(x in line for x in ["#", "rgb", "hsl", "blue", "slate", "gradient"]):
                    print(f"styles.css:{idx+1}: {line.strip()}")

print("\n--- TEMPLATES SEARCH ---")
for root, dirs, files in os.walk(templates_dir):
    for file in files:
        if file.endswith(".html"):
            path = os.path.join(root, file)
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
                # find body background definitions or inline styles
                matches = re.findall(r'body\s*\{[^}]*background[^}]*\}|style="[^"]*background[^"]*"', content, re.IGNORECASE)
                if matches:
                    print(f"{file}:")
                    for m in matches:
                        print(f"  {m}")
