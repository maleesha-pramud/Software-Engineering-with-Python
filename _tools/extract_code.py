"""List the code blocks in a note, or dump one, so a lab can be replayed
without re-reading the whole note.
Usage: python _tools/extract_code.py "Phase 4 Notes/57 Caching.md"          (list)
       python _tools/extract_code.py "Phase 4 Notes/57 Caching.md" 3        (print block 3)
Callout prefixes ('> ') are stripped. The first line of each block's heading is shown."""
import re, sys, pathlib

text = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
blocks, cur, lang, last = [], None, "", ""
for line in text.splitlines():
    bare = re.sub(r"^(>\s?)+", "", line)
    if cur is None:
        if bare.startswith("```"):
            cur, lang = [], bare[3:].strip()
        elif bare.startswith("#") or bare.startswith("> [!example"):
            last = bare.strip()
    elif bare.startswith("```"):
        blocks.append((lang, last, "\n".join(cur))); cur = None
    else:
        cur.append(bare)
if len(sys.argv) > 2:
    print(blocks[int(sys.argv[2])][2])
else:
    for i, (lg, h, body) in enumerate(blocks):
        print(f"{i:>3} [{lg or '-'}] {len(body.splitlines()):>3} lines  after: {h[:60]}")
