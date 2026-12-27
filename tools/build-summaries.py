#!/usr/bin/env python3
"""בונה summaries.js מארבעת ספרוני הסדנה (Markdown) שב-~/workspace/goals/15/files/.

שימוש: python3 tools/build-summaries.py
הפלט: summaries.js ליד index.html — נטען בעצלתיים רק כשנכנסים לטאב לימוד.
הטקסט נשמר כפי שהוא, כולל נקודות לא ברורות בסוגריים מרובעים.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path.home() / "workspace" / "goals" / "15" / "files"
OUT = ROOT / "summaries.js"

FILES = {
    "paragraph": "ספרון-לימוד-פסקה-לשיעור.md",
    "digest": "ספרון-לימוד-תמצות.md",
    "full": "ספרון-לימוד-סיכומים.md",
    "practice": "ספרון-ליווי-ליום-יום.md",
}


def read(name):
    p = SRC / FILES[name]
    if not p.exists():
        sys.exit(f"חסר קובץ מקור: {p}")
    return p.read_text(encoding="utf-8")


def clean(body):
    """מנקה קווי מפריד (---) ורווחים מיותרים בקצוות, בלי לגעת בטקסט עצמו."""
    lines = [ln for ln in body.split("\n") if ln.strip() != "---"]
    return "\n".join(lines).strip()


def split_sections(body):
    """מפצל גוף פרק לסעיפים לפי כותרות ## / ###.
    מחזיר [{level, heading, body}]; טקסט לפני הכותרת הראשונה = סעיף בלי כותרת."""
    sections = []
    cur = {"level": 0, "heading": "", "lines": []}
    for ln in body.split("\n"):
        m = re.match(r"^(#{2,3})\s+(.*)$", ln)
        if m:
            sections.append(cur)
            cur = {"level": len(m.group(1)), "heading": m.group(2).strip(), "lines": []}
        else:
            cur["lines"].append(ln)
    sections.append(cur)
    out = []
    for s in sections:
        text = clean("\n".join(s["lines"]))
        if s["heading"] or text:
            out.append({"level": s["level"], "heading": s["heading"], "body": text})
    return out


def parse_paragraphs(text):
    """## שיעור N: כותרת + פסקה."""
    lessons = {}
    parts = re.split(r"^## שיעור (\d+):\s*(.*)$", text, flags=re.M)
    # parts: [pre, n, title, body, n, title, body, ...]
    for i in range(1, len(parts), 3):
        n = int(parts[i])
        lessons[n] = {"title": parts[i + 1].strip(), "paragraph": clean(parts[i + 2])}
    return lessons


def parse_chapters(text):
    """# פרק N: כותרת, ואחריו סעיפים."""
    lessons = {}
    parts = re.split(r"^# פרק (\d+):\s*(.*)$", text, flags=re.M)
    for i in range(1, len(parts), 3):
        n = int(parts[i])
        lessons[n] = {"title": parts[i + 1].strip(), "sections": split_sections(parts[i + 2])}
    return lessons


def parse_practice(text):
    """## עבודה N: כותרת (משיעור N — ...)."""
    works = {}
    parts = re.split(r"^## עבודה (\d+):\s*(.*)$", text, flags=re.M)
    for i in range(1, len(parts), 3):
        n = int(parts[i])
        works[n] = {"title": parts[i + 1].strip(), "sections": split_sections(parts[i + 2])}
    return works


def main():
    para = parse_paragraphs(read("paragraph"))
    digest = parse_chapters(read("digest"))
    full = parse_chapters(read("full"))
    practice = parse_practice(read("practice"))

    lessons = []
    for n in range(1, 16):
        if n not in para or n not in digest or n not in full:
            sys.exit(f"שיעור {n} חסר באחד הקבצים")
        # כותרת המשנה של הסיכום המלא היא הסעיף הראשון אם הוא ## בלי גוף
        full_sections = full[n]["sections"]
        subtitle = ""
        if full_sections and full_sections[0]["level"] == 2 and not full_sections[0]["body"]:
            subtitle = full_sections[0]["heading"]
            full_sections = full_sections[1:]
        lessons.append({
            "n": n,
            "title": para[n]["title"],
            "subtitle": subtitle,
            "paragraph": para[n]["paragraph"],
            "digest": digest[n]["sections"],
            "full": full_sections,
            "practice": practice.get(n),
        })

    payload = json.dumps(lessons, ensure_ascii=False, separators=(",", ":"))
    OUT.write_text(
        "/* נוצר אוטומטית על ידי tools/build-summaries.py — לא לערוך ידנית. */\n"
        "window.BAMESILA_SUMMARIES = " + payload + ";\n",
        encoding="utf-8",
    )
    print(f"נכתב {OUT} ({OUT.stat().st_size:,} בתים), {len(lessons)} שיעורים")
    for l in lessons:
        print(f"  {l['n']:2d}. {l['title']} | תמצות {len(l['digest'])} סעיפים | "
              f"סיכום {len(l['full'])} סעיפים | עבודה: {'יש' if l['practice'] else 'אין'}")


if __name__ == "__main__":
    main()
