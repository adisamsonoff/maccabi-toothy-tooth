import pathlib

js_file = pathlib.Path("dist/index.js")
if js_file.exists():
    lines = js_file.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines[:160], start=1):
        print(f"{i}: {line}")
else:
    print("dist/index.js not found")
