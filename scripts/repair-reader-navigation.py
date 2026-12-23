#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "project_src")
reader = root / "src/components/TtsBookReaderView.tsx"
if not reader.exists():
    raise SystemExit("TTS reader component not found")

source = reader.read_text(encoding="utf-8")

# Remove the misleading claim that 60 books are stored locally/offline.
claim = re.compile(r"هذه.{0,24}60.{0,70}(?:كتاب|كتب).{0,60}(?:مخزن|مخزنة|مخزنه).{0,50}(?:محلي|بدون|إنترنت|انترنت)", re.I)
source, removed = claim.subn("", source)
if removed == 0:
    # Try common exact/typographic variants in the reader component.
    variants = [
        "هذه الـ 60 كتاب مخزنة محليًا بدون نت",
        "هذه ال 60 كتاب مخزنة محليا بدون نت",
        "هذه الـ60 كتاب مخزنة محليا بدون إنترنت",
        "هذه الـ 60 كتاب مخزنة محليا بدون إنترنت",
    ]
    for value in variants:
        source = source.replace(value, "")
    if any(v in source for v in variants):
        raise SystemExit("Misleading offline-books claim remains in reader")
    # If wording is stored in another component, scan all source files before allowing a silent pass.
    matches = []
    for path in (root / "src").rglob("*"):
        if path.is_file() and path.suffix in {".tsx", ".ts", ".jsx", ".js"}:
            body = path.read_text(encoding="utf-8", errors="ignore")
            if claim.search(body):
                matches.append(str(path.relative_to(root)))
    if matches:
        raise SystemExit("Offline-books claim found outside TTS reader: " + ", ".join(matches))
else:
    print(f"Removed {removed} misleading offline-books claim(s) from reader")

# The reader must always expose a back action. Prefer the parent-provided
# navigation callback; use browser history only as a fallback.
conditional = "{onBack && <button type=\"button\" onClick={onBack}"
if conditional in source:
    source = source.replace(
        conditional,
        "{<button type=\"button\" onClick={() => { if (onBack) onBack(); else window.history.back(); }}"
    )
elif 'onClick={() => { if (onBack) onBack(); else window.history.back(); }}' not in source:
    raise SystemExit("Could not locate the reader's conditional back button safely")

if 'onClick={() => { if (onBack) onBack(); else window.history.back(); }}' not in source:
    raise SystemExit("Reader back button callback was not installed")
if "رجوع" not in source:
    raise SystemExit("Reader back button label is missing")

reader.write_text(source, encoding="utf-8")

# Guard against the same misleading sentence being duplicated in another UI source file.
remaining = []
for path in (root / "src").rglob("*"):
    if path.is_file() and path.suffix in {".tsx", ".ts", ".jsx", ".js"}:
        body = path.read_text(encoding="utf-8", errors="ignore")
        if claim.search(body):
            remaining.append(str(path.relative_to(root)))
if remaining:
    raise SystemExit("Misleading offline-books sentence remains: " + ", ".join(remaining))

print("Reader repair passed: misleading offline claim removed; visible back button always rendered.")
