"""Detect highlights that already exist inside an uploaded file.

Each supported format has one extractor that returns ``RawHighlight`` records:
the marked text plus the page/slide/colour it was found on.

A second step maps every raw highlight back to a chapter and to a
``[start, end)`` range (UTF-16 offsets, the same unit the rest of the app uses)
in that chapter's stored text, so imported highlights behave exactly like ones
the reader made in the app.

Mapping never simply takes the first occurrence of the text:

* it prefers the chapter and the paragraph the page/slide points at;
* it advances a per-chapter cursor, so a phrase that appears many times lands
  in reading order;
* it falls back to whitespace- and hyphenation-insensitive matching to absorb
  the small differences between the extracted text and the parsed chapter text.

A highlight that still cannot be placed is returned with ``unmapped=True`` so
the caller can report it instead of silently dropping it.
"""
import io
import re
from typing import NamedTuple, Optional

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_HYPHENS = "-\u2010\u2011"
_BREAKS = "\r\n"


class ExtractError(Exception):
    """Raised when a file's highlights cannot be read at all."""


class RawHighlight(NamedTuple):
    """One marked span found in the original file, before mapping."""
    text: str
    page: Optional[int] = None
    slide: Optional[int] = None
    color: Optional[str] = None


# ------------------------------------------------------------------ UTF-16
def _to_units(text: str) -> str:
    """Text re-encoded so one Python character == one UTF-16 code unit.

    Astral characters become their two surrogate units, exactly the two code
    units JavaScript (and this project's offsets) count them as, so an index
    into the result is a UTF-16 offset.
    """
    out = []
    for ch in text:
        cp = ord(ch)
        if cp > 0xFFFF:
            cp -= 0x10000
            out.append(chr(0xD800 + (cp >> 10)))
            out.append(chr(0xDC00 + (cp & 0x3FF)))
        else:
            out.append(ch)
    return "".join(out)


# -------------------------------------------------------------- extraction
def _merge_runs(runs, colorfn):
    """Yield (text, color) for each run of consecutive highlighted runs."""
    buf, color = [], None
    for run in runs:
        c = colorfn(run)
        if c:
            if not buf:
                color = c
            buf.append(getattr(run, "text", "") or "")
        elif buf:
            yield "".join(buf), color
            buf, color = [], None
    if buf:
        yield "".join(buf), color


def _tidy(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _extract_pdf(data: bytes, import_underlines: bool = False) -> list:
    """PyMuPDF: read Highlight (and optionally Underline/Squiggly) annotations."""
    try:
        import pymupdf as fitz
    except ImportError:                                  # older PyMuPDF
        import fitz
    try:
        pdf = fitz.open(stream=data, filetype="pdf")
    except Exception:
        raise ExtractError("Could not read this PDF to find its highlights.")
    if pdf.needs_pass:
        raise ExtractError("This PDF is password-protected; highlights cannot be read from it.")
    wanted = {"Highlight"}
    if import_underlines:
        wanted |= {"Underline", "Squiggly"}
    out = []
    try:
        for pno, page in enumerate(pdf, start=1):
            annots = page.annots()
            if not annots:
                continue
            for annot in annots:
                try:
                    kind = annot.type[1]
                except Exception:
                    kind = ""
                if kind not in wanted:
                    continue
                text = _annot_text(fitz, page, annot)
                if text:
                    out.append(RawHighlight(text, page=pno))
    finally:
        pdf.close()
    return out


def _points(verts) -> list:
    """Flatten PyMuPDF annotation vertices into a list of (x, y) tuples.

    Depending on the release, ``vertices`` is a flat sequence of points (often
    plain (x, y) tuples) or a list of quads; both shapes are flattened here so
    the caller can group the points in fours and still get the right rectangles.
    """
    out = []
    for item in verts:
        if hasattr(item, "x"):
            out.append((item.x, item.y))
        elif isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[0], (int, float)):
            out.append((item[0], item[1]))          # a single point
        else:                                        # a quad = a sequence of points
            for p in item:
                out.append((p.x, p.y) if hasattr(p, "x") else (p[0], p[1]))
    return out


def _annot_rects(fitz, annot) -> list:
    """The annotation's quads as rectangles, merged where they share a line."""
    rects = []
    verts = getattr(annot, "vertices", None)
    if verts:
        pts = _points(verts)
        for i in range(0, len(pts) - 3, 4):
            quad = pts[i:i + 4]
            xs = [x for x, _ in quad]
            ys = [y for _, y in quad]
            rects.append(fitz.Rect(min(xs), min(ys), max(xs), max(ys)))
    if not rects:
        rects = [fitz.Rect(annot.rect)]
    rects.sort(key=lambda r: (round(r.y0 / 3), r.x0))
    merged = []
    for r in rects:
        if merged and abs(merged[-1].y0 - r.y0) < 3 and r.x0 - merged[-1].x1 < 24:
            m = merged[-1]
            merged[-1] = fitz.Rect(min(m.x0, r.x0), min(m.y0, r.y0), max(m.x1, r.x1), max(m.y1, r.y1))
        else:
            merged.append(r)
    return merged


def _annot_text(fitz, page, annot) -> str:
    """The text a highlight/underline annotation covers, line by line."""
    parts = []
    for r in _annot_rects(fitz, annot):
        box = fitz.Rect(r.x0 - 2, r.y0 - 1.5, r.x1 + 2, r.y1 + 1.5)
        try:
            t = page.get_textbox(box) or ""
        except Exception:
            t = ""
        t = _tidy(t)
        if t:
            parts.append(t)
    return " ".join(parts).strip()


def _docx_run_color(run_el) -> Optional[str]:
    """The highlight colour of a Word run from its raw XML, or None.

    Reads w:highlight (the toolbar highlighter) and w:shd (cell/paragraph
    shading), ignoring 'none', 'auto' and white, which are not highlights.
    """
    rpr = run_el.find(_W + "rPr")
    if rpr is None:
        return None
    hl = rpr.find(_W + "highlight")
    if hl is not None:
        val = hl.get(_W + "val")
        if val and val.lower() != "none":
            return val
    shd = rpr.find(_W + "shd")
    if shd is not None:
        fill = shd.get(_W + "fill")
        if fill and fill.lower() not in ("auto", "none", "ffffff"):
            return fill
    return None


def _iter_docx_paragraphs(doc):
    """Every paragraph in the body, including those inside tables."""
    for par in doc.paragraphs:
        yield par
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for par in cell.paragraphs:
                    yield par


def _extract_docx(data: bytes, **_ignored) -> list:
    """python-docx + raw XML: runs with w:highlight or a w:shd fill colour."""
    import docx
    try:
        doc = docx.Document(io.BytesIO(data))
    except Exception:
        raise ExtractError("Could not read this Word file to find its highlights.")
    out = []
    for par in _iter_docx_paragraphs(doc):
        for text, color in _merge_runs(par.runs, lambda r: _docx_run_color(r._element)):
            t = _tidy(text)
            if t:
                out.append(RawHighlight(t, color=color))
    return out


def _pptx_run_color(run) -> Optional[str]:
    """The a:highlight colour of a PowerPoint run from its raw XML, or None."""
    rpr = run._r.find(_A + "rPr")
    if rpr is None:
        return None
    hl = rpr.find(_A + "highlight")
    if hl is None:
        return None
    srgb = hl.find(_A + "srgbClr")
    if srgb is not None:
        return srgb.get("val")
    scheme = hl.find(_A + "schemeClr")
    return scheme.get("val") if scheme is not None else None


def _walk_shapes(shapes):
    for shape in shapes:
        if hasattr(shape, "shapes"):
            yield from _walk_shapes(shape.shapes)
        else:
            yield shape


def _extract_pptx(data: bytes, **_ignored) -> list:
    """python-pptx + raw XML: runs carrying an a:highlight in their properties."""
    from pptx import Presentation
    try:
        prs = Presentation(io.BytesIO(data))
    except Exception:
        raise ExtractError("Could not read this PowerPoint file to find its highlights.")
    out = []
    for n, slide in enumerate(prs.slides, start=1):
        for shape in _walk_shapes(slide.shapes):
            if not getattr(shape, "has_text_frame", False):
                continue
            for para in shape.text_frame.paragraphs:
                for text, color in _merge_runs(para.runs, _pptx_run_color):
                    t = _tidy(text)
                    if t:
                        out.append(RawHighlight(t, slide=n, color=color))
    return out


def extract(data: bytes, ext: str, import_underlines: bool = False) -> list:
    """Return the highlights already present in `data`, in reading order.

    `ext` is the file extension (with or without a leading dot). Formats with
    no highlight concept (TXT, MD, legacy DOC/PPT) return an empty list.
    """
    ext = (ext or "").lower()
    if not ext.startswith("."):
        ext = "." + ext
    if ext == ".pdf":
        return _extract_pdf(data, import_underlines)
    if ext == ".docx":
        return _extract_docx(data)
    if ext == ".pptx":
        return _extract_pptx(data)
    return []


# ------------------------------------------------------------------ mapping
def _norm_map(units: str, keep_spaces: bool):
    """Normalise text for fuzzy matching, keeping a map back to offsets.

    Lower-cases, collapses whitespace, and drops a hyphen that was inserted at
    a line break (the classic reason the extracted text and the parsed chapter
    text disagree). Returns (normalised_text, [offset per normalised char]).
    """
    out, mp = [], []
    i, n = 0, len(units)
    while i < n:
        c = units[i]
        if c in _HYPHENS and i + 1 < n and units[i + 1] in _BREAKS:
            i += 1                       # word split over a line: drop the hyphen
            continue
        if c.isspace():
            if keep_spaces and (not out or out[-1] != " "):
                out.append(" ")
                mp.append(i)
            i += 1
            continue
        out.append(c.lower())
        mp.append(i)
        i += 1
    return "".join(out), mp


def _norm_string(s: str, keep_spaces: bool) -> str:
    return _norm_map(s, keep_spaces)[0].strip() if keep_spaces else _norm_map(s, False)[0]


def _region(ch: dict, raw: RawHighlight, total: int):
    """The [start, end) slice of the chapter the page/slide points at."""
    paras = ch.get("paragraphs") or []
    if raw.page is not None:
        sel = [p for p in paras if p.get("page") == raw.page]
        if sel:
            return min(p["start"] for p in sel), max(p["end"] for p in sel)
    if raw.slide is not None:
        sel = [p for p in paras if p.get("slide") == raw.slide]
        if sel:
            return min(p["start"] for p in sel), max(p["end"] for p in sel)
    return 0, total


def _candidates(raw: RawHighlight, chapters: list) -> list:
    """Chapters the raw highlight could belong to, best guess first."""
    if raw.page is not None:
        c = [ch for ch in chapters
             if ch.get("page_start") and ch.get("page_end") and ch["page_start"] <= raw.page <= ch["page_end"]]
        if c:
            return c
    if raw.slide is not None:
        c = [ch for ch in chapters
             if ch.get("slide_start") and ch.get("slide_end") and ch["slide_start"] <= raw.slide <= ch["slide_end"]]
        if c:
            return c
    return chapters


def _search_exact(units: str, needle: str, rstart: int, rend: int, hint: int):
    """First exact occurrence inside the region, preferring one at/after hint."""
    if not needle:
        return None
    pos = units.find(needle, max(rstart, hint), rend)
    if pos < 0:
        pos = units.find(needle, rstart, rend)
    if pos < 0:
        return None
    return pos, pos + len(needle)


def _search_norm(units: str, needle: str, rstart: int, rend: int, hint: int,
                 cache: dict, key, keep_spaces: bool):
    """Whitespace/hyphen-insensitive search, still preferring a match at/after hint."""
    ck = (key, keep_spaces, "u")
    if ck not in cache:
        cache[ck] = _norm_map(units, keep_spaces)
    norm, mp = cache[ck]
    nneedle = _norm_string(needle, keep_spaces)
    if not nneedle:
        return None
    nk = (key, keep_spaces, "n")
    if cache.get(nk) != nneedle:
        cache[nk] = nneedle
    first, start, scanned = None, 0, 0
    while scanned < 200:
        i = norm.find(nneedle, start)
        if i < 0:
            break
        o_start, o_end = mp[i], mp[i + len(nneedle) - 1] + 1
        if rstart <= o_start and o_end <= rend:
            if first is None:
                first = (o_start, o_end)
            if o_start >= hint:
                return o_start, o_end
        start, scanned = i + 1, scanned + 1
    return first


def _match_chapter(ch: dict, needle: str, raw: RawHighlight, cursor: dict, cache: dict):
    """Locate `needle` in one chapter, returning (start, end) UTF-16 offsets."""
    uk = ("u", ch["id"])
    if uk not in cache:
        cache[uk] = _to_units(ch["text"])
    units = cache[uk]
    total = len(units)
    rstart, rend = _region(ch, raw, total)
    hint = max(rstart, cursor.get(ch["id"], rstart))
    res = _search_exact(units, needle, rstart, rend, hint)
    if res:
        return res
    res = _search_norm(units, needle, rstart, rend, hint, cache, ch["id"], True)
    if res:
        return res
    return _search_norm(units, needle, rstart, rend, hint, cache, ch["id"], False)


def map_highlights(raws: list, chapters: list) -> list:
    """Map raw highlights to chapters and offsets.

    Returns a list of dicts with chapter_id/start/end/text/page/slide/color and
    an `unmapped` flag (plus a human-readable reason when unmapped).
    """
    cursor, cache, results = {}, {}, []
    for raw in raws:
        needle = _to_units((raw.text or "").strip())
        hit = None
        for ch in _candidates(raw, chapters):
            res = _match_chapter(ch, needle, raw, cursor, cache)
            if res:
                cursor[ch["id"]] = res[1]
                hit = (ch, res)
                break
        if hit:
            ch, (start, end) = hit
            results.append({
                "chapter_id": ch["id"], "start": start, "end": end,
                "text": (raw.text or "").strip(), "page_number": raw.page,
                "slide_number": raw.slide, "color": raw.color, "unmapped": False, "reason": None,
            })
        else:
            results.append({
                "chapter_id": None, "start": None, "end": None,
                "text": (raw.text or "").strip(), "page_number": raw.page,
                "slide_number": raw.slide, "color": raw.color, "unmapped": True,
                "reason": "This highlighted text could not be found in the parsed document.",
            })
    return results
