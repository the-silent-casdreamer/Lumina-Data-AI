import os

search_dir = "c:/Users/NIÑOS/Downloads/Lumina-Data-AI/Lumina-Data-AI"
for root, dirs, files in os.walk(search_dir):
    # skip venv and .git
    if "venv" in root or ".git" in root or ".gemini" in root:
        continue
    for file in files:
        if file.endswith((".html", ".css", ".py", ".js")):
            path = os.path.join(root, file)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    content = f.read()
                    if "brand-cream" in content:
                        print(f"FOUND 'brand-cream' in {path}")
            except Exception as e:
                pass
