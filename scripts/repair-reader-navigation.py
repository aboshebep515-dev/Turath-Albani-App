#!/usr/bin/env python3
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "project_src")
src = root / "src"
if not src.exists():
    raise SystemExit("Application source directory not found")

# The claim may use Arabic-Indic digits, alternate spellings, or be outside src.
# Search text-bearing application files throughout the extracted project.
digits = r"(?:60|٦٠|۶۰)"
claim = re.compile(
    rf"(?s)[^.!؟\n]{{0,100}}(?:{digits})[^.!؟\n]{{0,100}}"
    r"(?:كتاب|كتب)[^.!؟\n]{0,120}"
    r"(?:مخزن|مخزنة|مخزنه|محلي|محلية|بدون\s*نت|بدون\s*إنترنت|بدون\s*انترنت)"
    r"[^.!؟\n]{0,100}[.!؟]?",
    re.I,
)
text_suffixes = {
    ".tsx", ".ts", ".jsx", ".js", ".html", ".htm", ".json", ".md",
    ".txt", ".xml", ".css", ".scss"
}
skip_parts = {"node_modules", ".git", "dist", "build", ".gradle"}
removed = 0
scanned = 0
for path in root.rglob("*"):
    if not path.is_file() or path.suffix.lower() not in text_suffixes:
        continue
    if any(part in skip_parts for part in path.parts):
        continue
    try:
        body = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    scanned += 1
    updated, count = claim.subn("", body)
    if count:
        path.write_text(updated, encoding="utf-8")
        removed += count

# A build may contain the claim already removed by an earlier repair layer.
# Do not fail merely because the exact claim was not found: verify its absence
# across all text-bearing project files instead.
remaining = []
for path in root.rglob("*"):
    if not path.is_file() or path.suffix.lower() not in text_suffixes:
        continue
    if any(part in skip_parts for part in path.parts):
        continue
    try:
        body = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    if claim.search(body):
        remaining.append(str(path.relative_to(root)))
if remaining:
    raise SystemExit("Misleading offline-books sentence remains: " + ", ".join(remaining))

reader = src / "components/TtsBookReaderView.tsx"
if not reader.exists():
    raise SystemExit("TTS reader component not found")
source = reader.read_text(encoding="utf-8")

# Always show a back button in the reader. Use the parent navigation callback
# when supplied; browser history is only a fallback, never the home action.
conditional = '{onBack && <button type="button" onClick={onBack}'
action = 'onClick={() => { if (onBack) onBack(); else window.history.back(); }}'
if conditional in source:
    source = source.replace(conditional, '{<button type="button" ' + action)
elif action not in source:
    raise SystemExit("Could not safely locate the reader's conditional back button")
if action not in source or "رجوع" not in source:
    raise SystemExit("Reader back button action or label missing")
reader.write_text(source, encoding="utf-8")

print(
    f"Reader repair passed: removed {removed} misleading claim(s); "
    f"verified absence across {scanned} text files; visible back button always rendered."
)
