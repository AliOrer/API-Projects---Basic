import os
import re
import urllib.parse
from datetime import datetime, timedelta, timezone

IGNORE_DIRS = {".git", ".github", "node_modules", "__pycache__", ".vscode"}
TARGET_EXTS = {".html", ".css", ".js"}

tsi = timezone(timedelta(hours=3))
now_str = datetime.now(tsi).strftime("%d.%m.%Y %H:%M (TSI)")

projects = []
total_lines = 0
total_files = 0

for entry in sorted(os.listdir(".")):
    if not os.path.isdir(entry) or entry in IGNORE_DIRS or entry.startswith("."):
        continue

    counts = {".html": 0, ".css": 0, ".js": 0}
    proj_lines = 0
    has_readme = False
    missing_title = False
    missing_viewport = False
    missing_alt = False

    for root, _, files in os.walk(entry):
        for fname in files:
            fpath = os.path.join(root, fname)
            if fname.lower() == "readme.md":
                has_readme = True
                continue

            ext = os.path.splitext(fname)[1].lower()
            if ext in TARGET_EXTS:
                counts[ext] += 1
                total_files += 1
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    lines = len(content.splitlines())
                    proj_lines += lines
                    total_lines += lines

                    if ext == ".html":
                        low = content.lower()
                        if "<title" not in low:
                            missing_title = True
                        if 'name="viewport"' not in low and "name='viewport'" not in low:
                            missing_viewport = True
                        for img_tag in re.findall(r"<img\b[^>]*>", low):
                            if "alt=" not in img_tag:
                                missing_alt = True
                except Exception:
                    pass

    if sum(counts.values()) == 0:
        continue

    issues = []
    if not has_readme:
        issues.append("No README")
    if missing_title:
        issues.append("No `<title>`")
    if missing_viewport:
        issues.append("No `viewport`")
    if missing_alt:
        issues.append("Missing `alt`")

    status = "✅ Clean" if not issues else "⚠️ " + ", ".join(issues)
    encoded = urllib.parse.quote(entry)
    files_summary = f"{counts['.html']} HTML · {counts['.css']} CSS · {counts['.js']} JS"
    projects.append(f"| [**{entry}**](./{encoded}/) | {files_summary} | `{proj_lines}` | {status} |")

table_header = (
    "<!-- CATALOG:START -->\n\n"
    f"**Total Projects:** `{len(projects)}` · **Total Files:** `{total_files}` · "
    f"**Total Lines:** `{total_lines:,}` · **Last Audit:** `{now_str}`\n\n"
    "| Project | Files | Lines | Audit Status |\n"
    "| :--- | :--- | :---: | :--- |\n"
)

table_body = "\n".join(projects) if projects else "| *No projects found* | - | - | - |"
catalog_block = f"{table_header}{table_body}\n\n<!-- CATALOG:END -->"

readme_file = "readme.md" if os.path.exists("readme.md") else "README.md"
if os.path.exists(readme_file):
    with open(readme_file, "r", encoding="utf-8") as f:
        readme = f.read()
else:
    readme = "# Projects Catalog\n"

if "<!-- CATALOG:START -->" in readme and "<!-- CATALOG:END -->" in readme:
    updated = re.sub(
        r"<!-- CATALOG:START -->.*?<!-- CATALOG:END -->",
        catalog_block,
        readme,
        flags=re.DOTALL,
    )
else:
    updated = readme.rstrip() + "\n\n## 📂 Project Catalog & Audit\n\n" + catalog_block + "\n"

with open(readme_file, "w", encoding="utf-8") as f:
    f.write(updated)