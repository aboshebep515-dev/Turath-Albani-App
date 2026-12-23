#!/usr/bin/env python3
"""Repair and validate the fatwa topic filters and search UI without changing fatwa records."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "project_src")
view_path = root / "src/components/FatwasView.tsx"
data_path = root / "src/data/initialData.ts"
if not view_path.is_file() or not data_path.is_file():
    raise SystemExit("Fatwa source files are missing")

source = view_path.read_text(encoding="utf-8")

old_topics = """  const topics = [
    'all',
    ...Array.from(new Set(fatwas.map((f) => f.topic).filter(Boolean))),
  ];"""
new_topics = """  // Stable topic buttons: never hide a section because stored records use a spelling variant.
  const topics = [
    'all',
    'منهج وأخلاق',
    'فقه وصلاة',
    'عقيدة',
    'معاملات',
    'فتاوى عامة',
    'جنائز وبدع',
    'علوم الحديث',
  ];"""
if old_topics in source:
    source = source.replace(old_topics, new_topics, 1)
elif "const topics = [" not in source or all(label not in source for label in ["منهج وأخلاق", "فقه وصلاة", "عقيدة", "معاملات", "فتاوى عامة", "جنائز وبدع", "علوم الحديث"]):
    raise SystemExit("Fatwa topic-button block is neither original nor already repaired")

old_filter = """  const filteredFatwas = fatwas.filter((f) => {
    const normTopic = (value: string) => stripArabicDiacritics(value || '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/ـ/g, '').replace(/\\s+/g, ' ').trim().toLowerCase();
    if (activeTopic !== 'all' && normTopic(f.topic) !== normTopic(activeTopic)) return false;
    if (!appliedSearchQuery.trim()) return true;
    const cleanQ = normTopic(appliedSearchQuery);
    const cleanTitle = normTopic(f.title);
    const cleanQuestion = normTopic(f.question);
    const cleanAns = normTopic(f.answer);
    return cleanTitle.includes(cleanQ) || cleanQuestion.includes(cleanQ) || cleanAns.includes(cleanQ);
  });"""
new_filter = """  const normalizeArabic = (value: unknown) =>
    stripArabicDiacritics(String(value ?? ''))
      .normalize('NFKC')
      .replace(/[\\u064B-\\u065F\\u0670]/g, '')
      .replace(/ـ/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي')
      .replace(/[\\p{P}\\p{S}]/gu, ' ')
      .replace(/\\s+/g, ' ')
      .trim()
      .toLowerCase();

  const topicAliases: Record<string, string[]> = {
    'منهج وأخلاق': ['منهج وأخلاق', 'المنهج والأخلاق', 'منهج واخلاق', 'المنهج والاخلاق'],
    'فقه وصلاة': ['فقه وصلاة', 'فقه الصلاة', 'الفقه والصلاة', 'فقه وصلاه'],
    'عقيدة': ['عقيدة', 'العقيدة', 'عقيده'],
    'معاملات': ['معاملات', 'المعاملات', 'فقه المعاملات'],
    'فتاوى عامة': ['فتاوى عامة', 'الفتاوى العامة', 'فتاوي عامة'],
    'جنائز وبدع': ['جنائز وبدع', 'الجنائز والبدع', 'جنائز', 'الجنائز'],
    'علوم الحديث': ['علوم الحديث', 'علم الحديث', 'مصطلح الحديث'],
  };

  const matchesTopic = (topic: unknown, selected: string) => {
    if (selected === 'all') return true;
    const actual = normalizeArabic(topic);
    return (topicAliases[selected] || [selected]).some((alias) => normalizeArabic(alias) === actual);
  };

  const filteredFatwas = fatwas.filter((f) => {
    if (!matchesTopic(f.topic, activeTopic)) return false;
    const query = normalizeArabic(appliedSearchQuery);
    if (!query) return true;
    const record = f as Fatwa & { source?: string; url?: string; reference?: string };
    const searchable = [
      record.title,
      record.question,
      record.answer,
      record.topic,
      record.location,
      record.source,
      record.url,
      record.reference,
    ].map(normalizeArabic).join(' ');
    return searchable.includes(query);
  });"""
if old_filter in source:
    source = source.replace(old_filter, new_filter, 1)
elif "const matchesTopic =" not in source or "const normalizeArabic =" not in source:
    raise SystemExit("Fatwa filter block is neither original nor already repaired")

old_click = "onClick={() => { setActiveTopic(t); setSearchQuery(''); setAppliedSearchQuery(''); }}"
if old_click in source:
    source = source.replace(old_click, "onClick={() => setActiveTopic(t)}", 1)
elif "onClick={() => setActiveTopic(t)}" not in source:
    raise SystemExit("Fatwa topic click handler is missing")

old_search = '<button type="button" onClick={() => setAppliedSearchQuery(searchQuery.trim())} className="mt-2 w-full py-2 rounded-xl bg-amber-500 text-slate-950 font-bold font-cairo text-xs">بحث</button>'
new_search = '<button type="button" onClick={() => setAppliedSearchQuery(searchQuery.trim())} className="mt-2 w-full py-2 rounded-xl bg-amber-500 text-slate-950 font-bold font-cairo text-xs">ابحث في الفتاوى</button>'
if old_search in source:
    source = source.replace(old_search, new_search, 1)
elif new_search not in source:
    raise SystemExit("Fatwa search button is missing")

old_list = """      <div className="space-y-4">
        {filteredFatwas.map((f) => {"""
new_list = """      <div className="mb-3 text-xs text-emerald-200/80" aria-live="polite">
        عدد الفتاوى المطابقة: {filteredFatwas.length}
      </div>
      <div className="space-y-4">
        {filteredFatwas.length === 0 ? (
          <div className="rounded-2xl border border-amber-500/20 bg-[#0E291C] p-5 text-center text-sm text-amber-200">
            لا توجد فتاوى مطابقة لهذا الموضوع أو لعبارة البحث.
          </div>
        ) : filteredFatwas.map((f) => {"""
if old_list in source:
    source = source.replace(old_list, new_list, 1)
elif "لا توجد فتاوى مطابقة لهذا الموضوع" not in source:
    raise SystemExit("Fatwa results/empty-state block is missing")

view_path.write_text(source, encoding="utf-8")

# Verify the UI patch and report the existing records by their stored topic.
repaired = view_path.read_text(encoding="utf-8")
required = [
    "منهج وأخلاق", "فقه وصلاة", "عقيدة", "معاملات", "فتاوى عامة",
    "جنائز وبدع", "علوم الحديث", "const matchesTopic =",
    "record.location", "record.source", "ابحث في الفتاوى",
    "عدد الفتاوى المطابقة", "لا توجد فتاوى مطابقة لهذا الموضوع",
    "onClick={() => setActiveTopic(t)}",
]
missing = [item for item in required if item not in repaired]
if missing:
    raise SystemExit("Fatwa repair verification failed: " + ", ".join(missing))

data = data_path.read_text(encoding="utf-8")
start = data.find("export const INITIAL_FATWAS: Fatwa[] = [")
end = data.find("export const INITIAL_ARTICLES", start)
if start < 0 or end < 0:
    raise SystemExit("Could not locate INITIAL_FATWAS data block")
block = data[start:end]
topics = re.findall(r"topic:\\s*'([^']*)'", block)
counts = {topic: topics.count(topic) for topic in sorted(set(topics))}
print("FATWA_REPAIR_VERIFIED: 8 topic buttons; normalized aliases; combined topic+search filtering; title/question/answer/topic/location/source search; result count and empty state.")
print(f"Existing initial fatwa records: {len(topics)}; topic counts: {counts}")
