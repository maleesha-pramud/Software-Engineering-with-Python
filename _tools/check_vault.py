"""Check wikilinks in the vault: missing files, missing headings, missing images.
Usage: python _tools/check_vault.py            (whole vault)
       python _tools/check_vault.py "Phase 4 Notes"
Exit code 1 if anything is broken."""
import re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
scope = root / sys.argv[1] if len(sys.argv) > 1 else root
files = {p.stem: p for p in root.rglob("*.md") if ".obsidian" not in p.parts}
assets = {p.name for p in root.rglob("*") if p.suffix in (".svg", ".png", ".jpg")}
link = re.compile(r"(!?)\[\[([^\]|#\\]+)(?:#([^\]|\\]+))?(?:\\?\|[^\]]*)?\]\]")
fence = re.compile(r"```.*?```|`[^`\n]+`", re.S)   # code blocks and inline code

def headings(path):
    text = fence.sub("", path.read_text(encoding="utf-8"))
    return {re.sub(r"\s+", " ", m.strip()).lower()
            for m in re.findall(r"^#+\s+(.*)$", text, re.M)}

bad = 0
for note in sorted(scope.rglob("*.md")):
    if ".obsidian" in note.parts:
        continue
    text = fence.sub("", note.read_text(encoding="utf-8"))
    for bang, name, head in link.findall(text):
        name = name.strip()
        if bang:
            if name not in assets and name not in files:
                print(f"{note.name}: missing image {name}"); bad += 1
        elif name not in files:
            print(f"{note.name}: missing note [[{name}]]"); bad += 1
        elif head and head.strip().lower() not in headings(files[name]):
            print(f"{note.name}: [[{name}#{head}]] heading not found"); bad += 1
print("OK" if not bad else f"{bad} problem(s)")
sys.exit(1 if bad else 0)
