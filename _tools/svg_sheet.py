"""Write a contact sheet HTML of SVGs, to look at them in a browser.
Usage: python _tools/svg_sheet.py OUT.html file1.svg file2.svg ..."""
import pathlib, sys
out = pathlib.Path(sys.argv[1])
parts = ['<html><body style="background:#fff;font-family:sans-serif">']
for f in sys.argv[2:]:
    p = pathlib.Path(f).resolve()
    parts.append(f"<h4>{p.name}</h4>" + p.read_text(encoding="utf-8"))
out.write_text("\n".join(parts) + "</body></html>", encoding="utf-8")
print("wrote", out)
