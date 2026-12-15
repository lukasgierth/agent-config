#!/usr/bin/env python3
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
EXTERNAL = {"README.md", "AGENTS.md", "CHANGELOG.md", "CONTRIBUTING.md", "PLAN.md", "CIR-LOG.md"}
errors = []

for skill in sorted(SKILLS.iterdir()):
    if not skill.is_dir():
        continue
    md = skill / "SKILL.md"
    if not md.is_file():
        errors.append(f"{md}: missing")
        continue
    text = md.read_text()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        errors.append(f"{md}: missing frontmatter")
        continue
    fm = m.group(1)
    name = re.search(r"^name:\s*(.+)$", fm, re.M)
    desc = re.search(r"^description:\s*(.+)$", fm, re.M)
    if not name or name.group(1).strip() != skill.name:
        errors.append(f"{md}: name must equal directory name '{skill.name}'")
    if not desc or not desc.group(1).strip():
        errors.append(f"{md}: missing description")
    for doc in skill.glob("*.md"):
        for ref in re.findall(r"`([A-Z][A-Z0-9-]*\.md)`", doc.read_text()):
            if ref in EXTERNAL:
                continue
            if not (skill / ref).is_file():
                errors.append(f"{doc}: references missing sibling {ref}")

readme = (ROOT / "README.md").read_text()
table = re.search(r"^## Skills\n(.*?)(?=^## )", readme, re.M | re.S)
if not table:
    errors.append("README.md: no '## Skills' section")
else:
    listed = set(re.findall(r"^\|\s*`([a-z0-9-]+)`\s*\|", table.group(1), re.M))
    actual = {d.name for d in SKILLS.iterdir() if d.is_dir()}
    for missing in sorted(actual - listed):
        errors.append(f"README.md: skills table missing '{missing}'")
    for extra in sorted(listed - actual):
        errors.append(f"README.md: skills table lists unknown skill '{extra}'")

if errors:
    print("\n".join(errors))
    sys.exit(1)
print("skills ok")
