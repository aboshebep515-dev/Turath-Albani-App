#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "project_src")
src = root / "src"
if not src.exists():
    raise SystemExit("Application source directory not found")

# Remove only the misleading sentence wherever it is rendered in the reader UI.
claim = re.compile(r"هذه.{0,30}60.{0,80}(?:كتاب|كتب).{0,70}(?:مخزن|مخزنة|مخزنه).{0,60}(?:محلي|بدون|إنترنت|انترنت)", re.I)
removed = 0
for path in src.rglob("*"):
    if path.is_file() and path.suffix in {".tsx", ".ts", ".jsx", ".js"}:
        body = path.read_text(encoding="utf-8", errors="ignore")
        body, count = claim.subn("", body)
        if count:
            path.write_text(body, encoding="utf-8")
            removed += count
if removed == 0:
    raise SystemExit("Could not find the misleading 60-books offline sentence; refusing an unverified repair")

reader = src / "components/TtsBookReaderView.tsx"
if not reader.exists():
    raise SystemExit("TTS reader component not found")
source = reader.read_text(encoding="utf-8")

# Always show a back button in the reader. Use the parent navigation callback
# when supplied; browser history is only a fallback, never the home action.
conditional = '{onBack && <button type="button" onClick={onBack}'
if conditional in source:
    source = source.replace(
        conditional,
        '{<button type="button" onClick={() => { if (onBack) onBack(); else window.history.back(); }}'
    )
elif 'onClick={() => { if (onBack) onBack(); else window.history.back(); }}' not in source:
    raise SystemExit("Could not safely locate the reader's conditional back button")

if 'onClick={() => { if (onBack) onBack(); else window.history.back(); }}' not in source:
    raise SystemExit("Reader back callback missing after patch")
if "رجوع" not in source:
    raise SystemExit("Reader back button label is missing")
reader.write_text(source, encoding="utf-8")

remaining = []
for path in src.rglob("*"):
    if path.is_file() and path.suffix in {".tsx", ".ts", ".jsx", ".js"}:
        if claim.search(path.read_text(encoding="utf-8", errors="ignore")):
            remaining.append(str(path.relative_to(root)))
if remaining:
    raise SystemExit("Misleading offline-books sentence remains: " + ", ".join(remaining))

print(f"Reader repair passed: removed {removed} misleading offline claim(s); visible back button always rendered.")
