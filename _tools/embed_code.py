"""Refresh code blocks in notes from real lab files.

In a note, put a hidden marker line, then a fenced block (inside a callout or not):
    > [!example]- llm.py (new)
    > %% embed _tools/ai_labs/starter/llm.py %%
    > ```python
    > ...replaced by the file's current text...
    > ```
Usage: python _tools/embed_code.py "AI Engineering Notes/Pagebound - Season 3.md" [...]
"""
import pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
LANG = {".py": "python", ".diff": "diff", ".yml": "yaml", ".csv": "text", ".txt": "text", ".md": "markdown"}
NAMES = {"Dockerfile": "dockerfile", ".dockerignore": "text"}
marker = re.compile(r"^(>?\s?)%% embed (\S+) %%\s*$")

for name in sys.argv[1:]:
    note = root / name
    lines = note.read_text(encoding="utf-8").split("\n")
    out, i, n = [], 0, 0
    while i < len(lines):
        out.append(lines[i])
        m = marker.match(lines[i])
        if m:
            prefix, src = m.group(1), root / m.group(2)
            j = i + 1                                     # skip the old block
            if j < len(lines) and lines[j].lstrip("> ").startswith("```"):
                j += 1
                while j < len(lines) and not lines[j].lstrip("> ").startswith("```"):
                    j += 1
                j += 1
            body = src.read_text(encoding="utf-8").rstrip("\n").split("\n")
            q = lambda s: (prefix + s).rstrip() if s else prefix.rstrip()
            out.append(q("```" + (NAMES.get(src.name) or LANG.get(src.suffix, ""))))
            out += [q(s) for s in body]
            out.append(q("```"))
            i, n = j, n + 1
            continue
        i += 1
    note.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"{name}: refreshed {n} block(s)")
