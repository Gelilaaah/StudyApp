"""Turns an uploaded PDF / DOCX / PPTX / TXT / MD file into chapters.

parse_bytes() returns (title, chapters) with each chapter =
    {"title", "text", "word_count",
     "page_start", "page_end", "slide_start", "slide_end",
     "paragraphs": [{"text", "start", "end", "page", "slide"}]}

`text` is the chapter body; `start`/`end` are UTF-16 offsets of every paragraph
inside it (the same unit JavaScript uses), plus the page (PDF) or slide (PPTX)
that paragraph came from. That per-paragraph index is what lets an imported
highlight be mapped back to the exact spot it was marked in the original file.

Paragraphs inside a chapter are separated by a blank line.

No AI is used here. Chapter structure comes from the file itself: PDF bookmarks,
Word heading styles, PowerPoint title/section slides, Markdown headings, or
lines like "Chapter 3: Cells".
"""
import io
import re
from collections import Counter
from pathlib import Path
from typing import Optional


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
PPT_SLIDES_PER_CHAPTER = 10  # slides per chapter when there are no section headers


def _tidy(s):
    return re.sub(r"[ \t\u00a0]+", " ", s).strip()


def _words(s):
    return len(s.split())


def _u16len(s: str) -> int:
    """Length in UTF-16 code units (how JavaScript measures strings)."""
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def _loc(page: Optional[int] = None, slide: Optional[int] = None) -> dict:
    return {"page": page, "slide": slide}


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
    """items: [(kind, text, loc)] -> (doc_title, [{"title", "paras", "heading_loc"}]).

    Each paragraph is stored as {"text", "loc"} so the page/slide a paragraph
    came from survives all the way to the database.
    """
    doc_title = None
    if len(items) >= 2 and items[0][0] == "h" and items[1][0] == "h" and not _CHAPTER_RE.match(items[0][1]):
        doc_title = items[0][1]            # a lone title above the first real heading
        items = items[1:]

    chapters, cur, pre = [], None, []
    for item in items:
        kind, text = item[0], item[1]
        loc = (item[2] if len(item) > 2 else None) or {}
        para = {"text": text, "loc": loc}
        if kind == "h":
            if cur is not None and not cur["paras"]:
                cur["title"] = f'{cur["title"]} — {text}'   # e.g. "Part One" + "Chapter 1: Cells"
            else:
                if cur is not None:
                    chapters.append(cur)
                cur = {"title": text, "paras": [], "heading_loc": loc}
        elif cur is None:
            pre.append(para)
        else:
            cur["paras"].append(para)
    if cur is not None:
        chapters.append(cur)

    if not chapters:
        return doc_title, [{"title": fallback_title, "paras": pre, "heading_loc": {}}]
    if pre:                                  # text before the first heading
        if sum(_words(p["text"]) for p in pre) >= 60:
            chapters.insert(0, {"title": "Introduction", "paras": pre, "heading_loc": {}})
        else:
            chapters[0]["paras"] = pre + chapters[0]["paras"]
    return doc_title, chapters


def _make_chapter(title, paras, heading_loc=None):
    """Assemble one final chapter, computing UTF-16 paragraph offsets."""
    heading_loc = heading_loc or {}
    pieces, offset, meta = [], 0, []
    for i, p in enumerate(paras):
        txt = p["text"]
        if i:
            pieces.append("\n\n")
            offset += 2
        start = offset
        pieces.append(txt)
        offset += _u16len(txt)
        loc = p.get("loc") or {}
        meta.append({
            "text": txt, "start": start, "end": offset,
            "page": loc.get("page"), "slide": loc.get("slide"),
        })
    text = "".join(pieces)
    pages = [m["page"] for m in meta if m["page"] is not None]
    slides = [m["slide"] for m in meta if m["slide"] is not None]
    if heading_loc.get("page") is not None:
        pages.append(heading_loc["page"])
    if heading_loc.get("slide") is not None:
        slides.append(heading_loc["slide"])
    return {
        "title": title,
        "text": text,
        "word_count": _words(text),
        "page_start": min(pages) if pages else None,
        "page_end": max(pages) if pages else None,
        "slide_start": min(slides) if slides else None,
        "slide_end": max(slides) if slides else None,
        "paragraphs": meta,
    }


def _split_long(title, paras, heading_loc=None):
    """Keep chapters readable by splitting any very long one on paragraph breaks."""
    text = "\n\n".join(p["text"] for p in paras)
    if _words(text) <= MAX_CHAPTER_WORDS:
        return [_make_chapter(title, paras, heading_loc)]
    parts, cur, count = [], [], 0
    for p in paras:
        w = _words(p["text"])
        if cur and count + w > SPLIT_TARGET_WORDS:
            parts.append(cur)
            cur, count = [], 0
        cur.append(p)
        count += w
    if cur:
        parts.append(cur)
    return [
        _make_chapter(f"{title} — part {i + 1}", grp, heading_loc if i == 0 else None)
        for i, grp in enumerate(parts)
    ]


def _finalize(chapters):
    out = []
    for ch in chapters:
        paras = [{"text": p["text"].strip(), "loc": p.get("loc") or {}}
                 for p in ch["paras"] if p["text"].strip()]
        if not paras:
            continue
        title = _tidy(ch["title"])[:120] or "Untitled"
        out.extend(_split_long(title, paras, ch.get("heading_loc")))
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
            items.append(("h", md.group(1), None))
            if rest:
                items.append(("p", _join_lines(rest), None))
        elif is_heading(first):
            items.append(("h", first, None))
            if rest:
                items.append(("p", _join_lines(rest), None))
        else:
            items.append(("p", _join_lines(block.strip("\n")), None))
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
                items.append(("h", text, None))
            elif not levels and is_heading(text):
                items.append(("h", text, None))
            else:
                style = (par.style.name or "") if par.style is not None else ""
                items.append(("p", ("• " + text) if style.startswith("List") else text, None))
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
                items.append(("p", "\n".join(rows), None))
    title, chapters = _build_chapters(items, stem)
    return doc_title or title, chapters


# --------------------------------------------------------------------- pptx
def _walk_shapes(shapes):
    """Yield every leaf shape on a slide, descending into grouped shapes."""
    for shape in shapes:
        if hasattr(shape, "shapes"):       # a group shape: recurse
            yield from _walk_shapes(shape.shapes)
        else:
            yield shape


def _shape_text(shape) -> str:
    """The text of one PowerPoint shape (text frame and/or table)."""
    parts = []
    if getattr(shape, "has_text_frame", False):
        t = _tidy(shape.text_frame.text or "")
        if t:
            parts.append(t)
    if getattr(shape, "has_table", False):
        rows = []
        for row in shape.table.rows:
            cells = [_tidy(c.text) for c in row.cells]
            cells = [c for c in cells if c]
            if cells:
                rows.append(" | ".join(cells))
        if rows:
            parts.append("\n".join(rows))
    return "\n".join(parts)


def _slide_notes(slide) -> str:
    try:
        if not slide.has_notes_slide:
            return ""
        frame = slide.notes_slide.notes_text_frame
        return _tidy(frame.text) if frame is not None else ""
    except Exception:
        return ""


def _slide_layout_name(slide) -> str:
    try:
        return (slide.slide_layout.name or "").lower()
    except Exception:
        return ""


def _read_slides(prs, include_speaker_notes: bool):
    """Turn each slide into {"n", "title", "text", "layout", "section"}."""
    slides = []
    for index, slide in enumerate(prs.slides, start=1):
        title_shape = slide.shapes.title
        title = ""
        if title_shape is not None:
            title = _tidy(title_shape.text or "")
        body = []
        for shape in _walk_shapes(slide.shapes):
            if title_shape is not None and shape.element is title_shape.element:
                continue
            t = _shape_text(shape)
            if t:
                body.append(t)
        chunks = ([title] if title else []) + (["\n".join(body)] if body else [])
        text = "\n".join(chunks)
        if include_speaker_notes:
            notes = _slide_notes(slide)
            if notes:
                text += ("\nNotes: " + notes) if text else ("Notes: " + notes)
        layout = _slide_layout_name(slide)
        slides.append({
            "n": index, "title": title, "text": text, "layout": layout,
            "section": "section" in layout,
        })
    return slides


def _group_slides(slides):
    """Group slides into chapters: on section headers when present, else by count."""
    if any(s["section"] for s in slides[1:]) or (slides and slides[0]["section"]):
        groups, cur = [], []
        for s in slides:
            if s["section"] and cur:
                groups.append(cur)
                cur = []
            cur.append(s)
        if cur:
            groups.append(cur)
        return groups
    return [slides[i:i + PPT_SLIDES_PER_CHAPTER] for i in range(0, len(slides), PPT_SLIDES_PER_CHAPTER)]


def _parse_pptx(data, stem, max_pages=500, include_speaker_notes=False):
    from pptx import Presentation

    try:
        prs = Presentation(io.BytesIO(data))
    except Exception:
        raise ParseError("Could not read this PowerPoint file. Make sure it is a .pptx (not an old .ppt).")

    slides = _read_slides(prs, include_speaker_notes)
    n_slides = len(slides)
    if max_pages and n_slides > max_pages:
        raise ParseError(
            f"This presentation has {n_slides} slides, more than the limit of {max_pages}. "
            "Raise the limit in settings or split the file."
        )
    if not slides:
        raise ParseError("No readable text found. This presentation has no slides.")

    heading_loc = {}
    doc_title = stem
    first = slides[0]
    if "title" in first["layout"] and not first["section"] and len(first["title"].split()) <= 12:
        doc_title = first["title"] or stem
        heading_loc = {"slide": first["n"]}

    chapters = []
    for group in _group_slides(slides):
        paras = [{"text": s["text"], "loc": {"slide": s["n"]}} for s in group if s["text"].strip()]
        if not paras:
            continue
        label = group[0]["title"] or f"Slides {group[0]['n']}–{group[-1]['n']}"
        chapters.append({"title": label, "paras": paras, "heading_loc": {"slide": group[0]["n"]}})
    return doc_title, chapters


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
    for b in blocks:
        text = b["text"]
        if out and len(out[-1]["text"]) > 40 and not re.search(r'[.!?:;"”’)\]።]$', out[-1]["text"]) and text[:1].islower():
            out[-1]["text"] += " " + text
        else:
            out.append({"text": text, "loc": dict(b.get("loc") or {})})
    return out


def _from_title(blocks, title):
    """On a chapter's first page, drop text that belongs to the previous chapter."""
    t = _norm_title(title)
    if t:
        for i, b in enumerate(blocks):
            if len(b["text"]) < 200 and t in _norm_title(b["text"]):
                return blocks[i:]
    return blocks


def _parse_pdf(data, stem, max_pages=500):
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
    if max_pages and len(pdf) > max_pages:
        raise ParseError(
            f"This PDF has {len(pdf)} pages, more than the limit of {max_pages}. "
            "Raise the limit in settings or split the file."
        )

    page_blocks = []
    for pno, page in enumerate(pdf, start=1):
        blocks = []
        for b in page.get_text("blocks", sort=True):
            if b[6] != 0:                       # skip image blocks
                continue
            t = _clean_block(b[4])
            if t and not _PAGENUM_RE.match(t):
                blocks.append({"text": t, "loc": {"page": pno}})
        page_blocks.append(blocks)
    n_pages = len(page_blocks)

    if n_pages >= 4:                            # drop running headers / footers
        counts = Counter()
        for blocks in page_blocks:
            counts.update({_sig(b["text"]) for b in blocks if len(b["text"]) < 80})
        repeated = {s for s, c in counts.items() if c >= max(3, 0.4 * n_pages)}
        page_blocks = [[b for b in bl if not (len(b["text"]) < 80 and _sig(b["text"]) in repeated)] for bl in page_blocks]

    if sum(len(b["text"]) for bl in page_blocks for b in bl) < 200:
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
                chapters.append({"title": ttl, "paras": _merge_paragraphs(blocks),
                                 "heading_loc": {"page": page}})
            front = _merge_paragraphs([t for pg in range(1, entries[0][1]) for t in page_blocks[pg - 1]])
            if sum(_words(p["text"]) for p in front) >= 150:
                chapters.insert(0, {"title": "Front matter", "paras": front, "heading_loc": {}})
            return title, chapters

    # 2) "Chapter N" headings in the text
    items = []
    for blocks in page_blocks:
        for b in blocks:
            items.append(("h" if is_heading(b["text"]) else "p", b["text"], b["loc"]))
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
                "paras": _merge_paragraphs([b for pg in page_blocks[i:i + per] for b in pg]),
                "heading_loc": {},
            }
            for i in range(0, n_pages, per)
        ]
    return title, [{"title": title, "paras": _merge_paragraphs([b for bl in page_blocks for b in bl]),
                    "heading_loc": {}}]


# ------------------------------------------------------------------- public
def parse_bytes(data, filename, max_pages=500, include_speaker_notes=False):
    """Parse a file into (title, chapters).

    max_pages caps how many pages/slides are accepted (0 or None = no limit); a
    document over the cap is rejected so a huge file cannot stall the server.
    include_speaker_notes folds PowerPoint speaker notes into the slide text
    (default off, so notes are not highlighted or quizzed unless asked for).
    """
    ext = Path(filename).suffix.lower()
    stem = _tidy(re.sub(r"_+", " ", Path(filename).stem)) or "Document"
    if ext == ".pdf":
        title, chapters = _parse_pdf(data, stem, max_pages)
    elif ext == ".docx":
        title, chapters = _parse_docx(data, stem)
    elif ext == ".pptx":
        title, chapters = _parse_pptx(data, stem, max_pages, include_speaker_notes)
    elif ext in (".txt", ".md", ".markdown"):
        title, chapters = _parse_text(data, stem)
    else:
        raise ParseError("Unsupported file type. Upload a PDF, DOCX, PPTX, DOC, PPT, TXT or MD file.")
    chapters = _finalize(chapters)
    if not chapters:
        raise ParseError("No readable text was found in this file.")
    return title or stem, chapters
