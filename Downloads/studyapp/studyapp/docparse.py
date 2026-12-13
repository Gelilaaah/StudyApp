"""Turns an uploaded PDF / DOCX / TXT / MD file into chapters.

parse_bytes() returns (title, chapters) with chapters = [{"title", "text", "word_count"}].
Paragraphs inside a chapter are separated by a blank line.

No AI is used here. Chapter structure comes from the file itself: PDF bookmarks,
Word heading styles, Markdown headings, or lines like "Chapter 3: Cells".
"""
import io
import re
from collections import Counter
from pathlib import Path


class ParseError(Exception):
    pass


_NUM = (
    r"(?:\d{1,3}|[ivxlcdm]{1,7}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)"
)
_CHAPTER_RE = re.compile(rf"^\s*(chapter|unit|lesson|module|part)\s+{_NUM}\b\s*[:.\-–—]?\s*(.*)$", re.I)
_PAGENUM_RE = re.compile(r"^(page\s*)?\d{1,4}(\s*(/|of)\s*\d{1,4})?$", re.I)
_BULLET_RE = re.compile(r"^\s*([-*•▪●]|\d{1,2}[.)])\s+")
MAX_CHAPTER_WORDS = 6000     # longer chapters are split into parts
SPLIT_TARGET_WORDS = 3000


def _tidy(s):
    return re.sub(r"[ \t ]+", " ", s).strip()


def _words(s):
    return len(s.split())


def is_heading(line):
    line = line.strip()
    if not line or len(line) > 100 or "\n" in line:
        return False
    m = _CHAPTER_RE.match(line)
    if not m:
        return False
    rest = m.group(2).strip()
    if rest and rest[0].islower():          # "Part of the cell..." is a sentence, not a heading
        return False
    return len(rest.split()) <= 12


# ----------------------------------------------------------------- building
def _build_chapters(items, fallback_title):
    """items: [("h", heading_text) | ("p", paragraph_text)] -> (doc_title, [{"title","paras"}])."""
    doc_title = None
    if len(items) >= 2 and items[0][0] == "h" and items[1][0] == "h" and not _CHAPTER_RE.match(items[0][1]):
        doc_title = items[0][1]            # a lone title above the first real heading
        items = items[1:]

    chapters, cur, pre = [], None, []
    for kind, text in items:
        if kind == "h":
            if cur is not None and not cur["paras"]:
                cur["title"] = f'{cur["title"]} — {text}'   # e.g. "Part One" + "Chapter 1: Cells"
            else:
                if cur is not None:
                    chapters.append(cur)
                cur = {"title": text, "paras": []}
        elif cur is None:
            pre.append(text)
        else:
            cur["paras"].append(text)
    if cur is not None:
        chapters.append(cur)

    if not chapters:
        return doc_title, [{"title": fallback_title, "paras": pre}]
    if pre:                                  # text before the first heading
        if sum(_words(p) for p in pre) >= 60:
            chapters.insert(0, {"title": "Introduction", "paras": pre})
        else:
            chapters[0]["paras"] = pre + chapters[0]["paras"]
    return doc_title, chapters


def _split_long(title, text):
    if _words(text) <= MAX_CHAPTER_WORDS:
        return [{"title": title, "text": text, "word_count": _words(text)}]
    parts, cur, count = [], [], 0
    for p in text.split("\n\n"):
        w = _words(p)
        if cur and count + w > SPLIT_TARGET_WORDS:
            parts.append("\n\n".join(cur))
            cur, count = [], 0
        cur.append(p)
        count += w
    if cur:
        parts.append("\n\n".join(cur))
    return [
        {"title": f"{title} — part {i + 1}", "text": t, "word_count": _words(t)}
        for i, t in enumerate(parts)
    ]


def _finalize(chapters):
    out = []
    for ch in chapters:
        text = "\n\n".join(p for p in ch["paras"] if p.strip()).strip()
        if not text:
            continue
        title = _tidy(ch["title"])[:120] or "Untitled"
        out.extend(_split_long(title, text))
    return out


# --------------------------------------------------------------------- text
def _join_lines(block):
    lines = [l.strip() for l in block.split("\n")]
    if any(_BULLET_RE.match(l) for l in lines):
        return "\n".join(lines)               # keep lists as lists
    return " ".join(lines)


def _parse_text(data, stem):
    text = data.decode("utf-8-sig", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    items = []
    for block in re.split(r"\n\s*\n", text):
        if not block.strip():
            continue
        lines = block.strip("\n").split("\n")
        first = lines[0].strip()
        rest = "\n".join(lines[1:]).strip()
        md = re.match(r"^#{1,2}\s+(.+?)\s*#*$", first)
        if md:
            items.append(("h", md.group(1)))
            if rest:
                items.append(("p", _join_lines(rest)))
        elif is_heading(first):
            items.append(("h", first))
            if rest:
                items.append(("p", _join_lines(rest)))
        else:
            items.append(("p", _join_lines(block.strip("\n"))))
    title, chapters = _build_chapters(items, stem)
    return title, chapters


# --------------------------------------------------------------------- docx
def _heading_level(par):
    name = (par.style.name or "") if par.style is not None else ""
    if name == "Title":
        return 0
    m = re.match(r"Heading (\d)", name)
    return int(m.group(1)) if m else None


def _parse_docx(data, stem):
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    try:
        d = docx.Document(io.BytesIO(data))
    except Exception:
        raise ParseError("Could not read this Word file. Make sure it is a .docx (not an old .doc).")

    levels = Counter(_heading_level(p) for p in d.paragraphs if _heading_level(p))
    use = next((lvl for lvl in sorted(levels) if levels[lvl] >= 2), min(levels) if levels else None)

    doc_title, items = None, []
    for child in d.element.body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            par = Paragraph(child, d)
            text = _tidy(par.text)
            if not text:
                continue
            lvl = _heading_level(par)
            if lvl == 0:
                doc_title = doc_title or text
            elif lvl and use and lvl < use:
                doc_title = doc_title or text          # higher-level heading = book/part title
            elif lvl and use and lvl == use:
                items.append(("h", text))
            elif not levels and is_heading(text):
                items.append(("h", text))
            else:
                style = (par.style.name or "") if par.style is not None else ""
                items.append(("p", ("• " + text) if style.startswith("List") else text))
        elif tag == "tbl":
            rows = []
            for row in Table(child, d).rows:
                cells = []
                for cell in row.cells:
                    t = _tidy(cell.text)
                    if t and (not cells or cells[-1] != t):    # skip merged-cell duplicates
                        cells.append(t)
                if cells:
                    rows.append(" | ".join(cells))
            if rows:
                items.append(("p", "\n".join(rows)))
    title, chapters = _build_chapters(items, stem)
    return doc_title or title, chapters


# ---------------------------------------------------------------------- pdf
def _clean_block(text):
    t = re.sub(r"(\w)-\n([a-z])", r"\1\2", text)       # re-join hyphenated line breaks
    return re.sub(r"\s+", " ", t.replace("\n", " ")).strip()


def _sig(t):
    return re.sub(r"\d+", "#", t.lower())


def _norm_title(t):
    return re.sub(r"[\W_]+", "", t.lower())


def _merge_paragraphs(blocks):
    """Glue blocks that were split mid-sentence by columns or page breaks."""
    out = []
    for t in blocks:
        if out and len(out[-1]) > 40 and not re.search(r'[.!?:;"”’)\]።]$', out[-1]) and t[:1].islower():
            out[-1] += " " + t
        else:
            out.append(t)
    return out


def _from_title(blocks, title):
    """On a chapter's first page, drop text that belongs to the previous chapter."""
    t = _norm_title(title)
    if t:
        for i, b in enumerate(blocks):
            if len(b) < 200 and t in _norm_title(b):
                return blocks[i:]
    return blocks


def _parse_pdf(data, stem):
    try:
        import pymupdf as fitz  # current PyMuPDF name
    except ImportError:
        import fitz             # older PyMuPDF releases

    try:
        pdf = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise ParseError("Could not open this PDF. It may be damaged.")
    if pdf.needs_pass:
        raise ParseError("This PDF is password-protected.")

    page_blocks = []
    for page in pdf:
        blocks = []
        for b in page.get_text("blocks", sort=True):
            if b[6] != 0:                       # skip image blocks
                continue
            t = _clean_block(b[4])
            if t and not _PAGENUM_RE.match(t):
                blocks.append(t)
        page_blocks.append(blocks)
    n_pages = len(page_blocks)

    if n_pages >= 4:                            # drop running headers / footers
        counts = Counter()
        for blocks in page_blocks:
            counts.update({_sig(t) for t in blocks if len(t) < 80})
        repeated = {s for s, c in counts.items() if c >= max(3, 0.4 * n_pages)}
        page_blocks = [[t for t in bl if not (len(t) < 80 and _sig(t) in repeated)] for bl in page_blocks]

    if sum(len(t) for bl in page_blocks for t in bl) < 200:
        raise ParseError("No readable text found. This looks like a scanned PDF; OCR is not included.")

    meta_title = _tidy((pdf.metadata or {}).get("title") or "")
    title = meta_title if len(meta_title) > 3 and not meta_title.lower().endswith((".doc", ".docx", ".pdf")) else stem

    # 1) the PDF's own bookmarks
    toc = [t for t in pdf.get_toc(simple=True) if 1 <= t[2] <= n_pages]
    by_level = Counter(t[0] for t in toc)
    level = next((lvl for lvl in sorted(by_level) if by_level[lvl] >= 2), None)
    if level is not None:
        entries = []
        for lvl, ttl, page in toc:
            if lvl == level and (not entries or page > entries[-1][1]):
                entries.append((_tidy(ttl), page))
        if len(entries) >= 2:
            chapters = []
            for i, (ttl, page) in enumerate(entries):
                end = entries[i + 1][1] - 1 if i + 1 < len(entries) else n_pages
                blocks = []
                for pg in range(page, end + 1):
                    bl = page_blocks[pg - 1]
                    blocks += _from_title(bl, ttl) if (pg == page and i > 0) else bl
                chapters.append({"title": ttl, "paras": _merge_paragraphs(blocks)})
            front = _merge_paragraphs([t for pg in range(1, entries[0][1]) for t in page_blocks[pg - 1]])
            if sum(_words(p) for p in front) >= 150:
                chapters.insert(0, {"title": "Front matter", "paras": front})
            return title, chapters

    # 2) "Chapter N" headings in the text
    items = []
    for blocks in page_blocks:
        for t in blocks:
            items.append(("h" if is_heading(t) else "p", t))
    doc_title, chapters = _build_chapters(items, title)
    if len(chapters) >= 2:
        for ch in chapters:
            ch["paras"] = _merge_paragraphs(ch["paras"])
        return title, chapters

    # 3) no structure at all: group pages
    if n_pages > 15:
        per = 10
        return title, [
            {
                "title": f"Pages {i + 1}–{min(i + per, n_pages)}",
                "paras": _merge_paragraphs([t for pg in page_blocks[i:i + per] for t in pg]),
            }
            for i in range(0, n_pages, per)
        ]
    return title, [{"title": title, "paras": _merge_paragraphs([t for bl in page_blocks for t in bl])}]


# ------------------------------------------------------------------- public
def parse_bytes(data, filename):
    ext = Path(filename).suffix.lower()
    stem = _tidy(re.sub(r"_+", " ", Path(filename).stem)) or "Document"
    if ext == ".pdf":
        title, chapters = _parse_pdf(data, stem)
    elif ext == ".docx":
        title, chapters = _parse_docx(data, stem)
    elif ext in (".txt", ".md", ".markdown"):
        title, chapters = _parse_text(data, stem)
    else:
        raise ParseError("Unsupported file type. Upload a PDF, DOCX, TXT or MD file.")
    chapters = _finalize(chapters)
    if not chapters:
        raise ParseError("No readable text was found in this file.")
    return title or stem, chapters
