from pathlib import Path

path = Path(r"d:\PROGRAM FILE\HMS\ui\views\kot.py")
text = path.read_text(encoding="utf-8")
lines = text.splitlines()
new_lines = []
changed = False
for line in lines:
    stripped = line.lstrip()
    if stripped.startswith('print(') or stripped.startswith('print ('):
        idx = line.find('print')
        new_lines.append(line[:idx] + '# ' + line[idx:])
        changed = True
    else:
        new_lines.append(line)
if changed:
    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"Updated {path} with commented print statements.")
else:
    print(f"No active print statements found in {path}.")
