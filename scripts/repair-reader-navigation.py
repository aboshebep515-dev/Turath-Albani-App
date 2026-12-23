#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "project_src")
src = root / "src"
if not src.exists():
    raise SystemExit("Application source directory not found")

digits = ("60", "٦٠", "۶۰")
book_words = ("كتاب", "كتب")
storage_words = ("مخزن", "مخزنة", "مخزنه", "محلي", "محلية", "بدون نت", "بدون إنترنت", "بدون انترنت")
text_suffixes = {".tsx", ".ts", ".jsx", ".js", ".html", ".htm", ".json", ".md", ".txt", ".xml", ".css", ".scss"}
skip_parts = {"node_modules", ".git", "dist", "build", ".gradle"}

def claim_spans(text):
    spans = []
    for digit in digits:
        pos = 0
        while True:
            pos = text.find(digit, pos)
            if pos < 0:
                break
            left = max(0, pos - 180)
            right = min(len(text), pos + 320)
            window = text[left:right]
            if any(w in window for w in book_words) and any(w in window for w in storage_words):
                # Prefer removing the quoted JSX/string value containing the claim.
                qpos = [text.rfind(q, left, pos) for q in ('"', "'", '`')]
                qpos = [q for q in qpos if q >= left]
                start = max(qpos) + 1 if qpos else left
                ends = [text.find(q, pos, right) for q in ('"', "'", '`')]
                ends = [q for q in ends if q >= 0]
                end = min(ends) if ends else right
                # If no compact quoted phrase exists, trim to nearby sentence boundaries.
                if end - start > 320 or pos - start > 180:
                    candidates = [text.rfind(mark, left, pos) for mark in (".", "!", "؟", "\n")]
                    start = max([x + 1 for x in candidates if x >= 0] or [left])
                    candidates = [text.find(mark, pos, right) for mark in (".", "!", "؟", "\n")]
                    end = min([x + 1 for x in candidates if x >= 0] or [right])
                spans.append((start, end))
            pos += len(digit)
    # Merge overlapping spans.
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged

def contains_claim(text):
    return bool(claim_spans(text))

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
    spans = claim_spans(body)
    if spans:
        for start, end in reversed(spans):
            body = body[:start] + body[end:]
        path.write_text(body, encoding="utf-8")
        removed += len(spans)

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
    if contains_claim(body):
        remaining.append(str(path.relative_to(root)))
if remaining:
    raise SystemExit("Misleading offline-books sentence remains: " + ", ".join(remaining))

reader = src / "components/TtsBookReaderView.tsx"
if not reader.exists():
    raise SystemExit("TTS reader component not found")
source = reader.read_text(encoding="utf-8")
conditional = '{onBack && <button type="button" onClick={onBack}'
action = 'onClick={() => { if (onBack) onBack(); else window.history.back(); }}'
if conditional in source:
    source = source.replace(conditional, '{<button type="button" ' + action)
elif action not in source:
    raise SystemExit("Could not safely locate the reader's conditional back button")
if action not in source or "رجوع" not in source:
    raise SystemExit("Reader back button action or label missing")
reader.write_text(source, encoding="utf-8")

print(f"Reader repair passed: removed {removed} claim(s); verified absence across {scanned} text files; back button is always rendered.")
