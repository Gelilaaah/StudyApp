"""End-to-end checks. Run from the project folder:  python tests/test_app.py
Uses a throwaway database and never calls the real Claude API."""
import io
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["STUDY_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["UPLOAD_DIR"] = os.path.join(tempfile.mkdtemp(), "uploads")
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

import ai  # noqa: E402
import auth  # noqa: E402
import config  # noqa: E402
import convert  # noqa: E402
import db  # noqa: E402
import docparse  # noqa: E402
import highlight_import  # noqa: E402
import main  # noqa: E402
import sentence_completion  # noqa: E402
import storage  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "..", "samples", "photosynthesis.txt")
passed = 0


def check(cond, label):
    global passed
    assert cond, "FAILED: " + label
    passed += 1
    print("  ok  ", label)


# ------------------------------------------------------------ build fixtures
def make_pdf_with_bookmarks():
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    chapters = [("Cells", "A cell is the basic unit of life. Every living thing is made of cells. " * 12),
                ("Energy", "Energy flows through ecosystems from producers to consumers. " * 14),
                ("Genetics", "Genes carry the instructions that build and run an organism. " * 12)]
    for title, body in chapters:
        c.bookmarkPage(title)
        c.addOutlineEntry(title, title, level=0)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(72, 780, title)
        c.setFont("Helvetica", 11)
        y = 750
        words = body.split()
        line = ""
        for w in words:
            if len(line) > 80:
                c.drawString(72, y, line)
                y -= 16
                line = ""
            line += w + " "
        c.drawString(72, y, line)
        c.showPage()
    c.save()
    return buf.getvalue()


def make_pdf_headings_only():
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for i, name in enumerate(["Atoms", "Bonds"], 1):
        c.setFont("Helvetica-Bold", 16)
        c.drawString(72, 780, f"Chapter {i}: {name}")
        c.setFont("Helvetica", 11)
        c.drawString(72, 750, "This chapter explains how matter is built up from small particles. " * 2)
        c.drawString(72, 730, "Understanding structure helps predict how substances behave in reactions. " * 2)
        c.showPage()
    c.save()
    return buf.getvalue()


def make_docx():
    import docx

    d = docx.Document()
    d.add_heading("History Notes", 0)
    d.add_heading("The Roman Republic", 1)
    d.add_paragraph("The Roman Republic began in 509 BC when the monarchy was overthrown. Power was shared between elected officials called consuls.")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text, t.cell(1, 0).text, t.cell(1, 1).text = "Year", "Event", "509 BC", "Republic founded"
    d.add_heading("The Empire", 1)
    d.add_paragraph("Augustus became the first emperor in 27 BC, ending the Republic and beginning a long period of peace.")
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def make_pptx(with_notes=True, label="Biology 101"):
    """A deck with a title slide, a section-header slide and two content slides."""
    from pptx import Presentation

    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[0])          # Title Slide
    s.shapes.title.text = label
    s.placeholders[1].text = "An introduction"
    s = prs.slides.add_slide(prs.slide_layouts[2])          # Section Header
    s.shapes.title.text = "Cell Structure"
    for title, body in [("The Cell", "The cell is the basic unit of life."),
                        ("Organelles", "Mitochondria release energy from sugar.")]:
        sl = prs.slides.add_slide(prs.slide_layouts[1])     # Title and Content
        sl.shapes.title.text = title
        sl.placeholders[1].text = body
        if with_notes:
            sl.notes_slide.notes_text_frame.text = "Remember " + title
    b = io.BytesIO()
    prs.save(b)
    return b.getvalue()


def make_pdf_with_highlight(salt=""):
    """A PDF carrying a real Highlight annotation over the phrase 'basic unit of life'."""
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate([
        "Cells are the basic unit of life and every living thing is made of them.",
        "Energy flows through ecosystems from producers to consumers every single day.",
        "Genes carry the instructions that build and run a living organism over time.",
        "Water moves through the environment in a never ending cycle of evaporation. " + salt,
    ]):
        page.insert_text((72, 100 + i * 22), line, fontsize=12)
    rects = page.search_for("basic unit of life")
    assert rects, "fixture text was not laid out as expected"
    page.add_highlight_annot(rects)
    return doc.tobytes()


def make_pdf_with_underline(salt=""):
    """A PDF carrying an Underline annotation (ignored unless the setting is on)."""
    import pymupdf as fitz

    doc = fitz.open()
    page = doc.new_page()
    for i, line in enumerate([
        "Underlined words are marked by hand for study and revision this term.",
        "A second sentence fills the page so the parser accepts the document.",
        "A third sentence makes sure the extracted text is long enough. " + salt,
    ]):
        page.insert_text((72, 100 + i * 22), line, fontsize=12)
    rects = page.search_for("marked by hand")
    assert rects, "fixture text was not laid out as expected"
    page.add_underline_annot(rects)
    return doc.tobytes()


def make_docx_with_highlight(salt="first"):
    """A Word file whose 'basic unit of life' run carries the yellow highlighter."""
    import docx
    from docx.enum.text import WD_COLOR_INDEX

    d = docx.Document()
    d.add_heading("Biology Notes", 0)
    d.add_heading("The Cell", 1)
    p = d.add_paragraph()
    p.add_run("The cell is the ")
    r = p.add_run("basic unit of life")
    r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    p.add_run(" and every living thing is made of them.")
    d.add_paragraph("Variant " + salt + " keeps these files distinct.")
    b = io.BytesIO()
    d.save(b)
    return b.getvalue()


def make_pptx_with_highlight():
    """A slide whose 'release energy' run carries an a:highlight (yellow fill)."""
    from pptx import Presentation
    from pptx.oxml.ns import qn

    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[1])          # Title and Content
    s.shapes.title.text = "Cell Structure"
    para = s.placeholders[1].text_frame.paragraphs[0]
    para.add_run().text = "Mitochondria "
    run = para.add_run()
    run.text = "release energy"
    rpr = run._r.get_or_add_rPr()
    hl = rpr.makeelement(qn("a:highlight"), {})
    hl.append(rpr.makeelement(qn("a:srgbClr"), {"val": "FFFF00"}))
    rpr.append(hl)
    para.add_run().text = " from sugar."
    b = io.BytesIO()
    prs.save(b)
    return b.getvalue()


# -------------------------------------------------------------------- auth
print("Auth primitives")
_h = auth.hash_password("correct horse battery staple")
check(_h.startswith("pbkdf2_sha256$") and auth.verify_password("correct horse battery staple", _h), "password hashes and verifies")
check(not auth.verify_password("wrong password", _h), "wrong password rejected")
check(auth.verify_password("x", "garbage") is False, "corrupt hash never raises")
_tok = auth.create_token(7)
check(auth.decode_token(_tok) == 7, "signed token round-trips")
check(auth.decode_token(_tok + "x") is None, "tampered token rejected")
check(auth.decode_token(auth.create_token(7, ttl_hours=-1)) is None, "expired token rejected")

# ----------------------------------------------------------------- parsing
print("Parsing")
t, ch = docparse.parse_bytes(make_pdf_with_bookmarks(), "bio.pdf")
check([c["title"] for c in ch] == ["Cells", "Energy", "Genetics"], f"PDF bookmarks -> chapters {[c['title'] for c in ch]}")
check("Energy flows" in ch[1]["text"] and "cell" not in ch[1]["text"].lower(), "PDF chapter text is split at the right page")
t, ch = docparse.parse_bytes(make_pdf_headings_only(), "chem.pdf")
check(len(ch) == 2 and ch[0]["title"].startswith("Chapter 1"), "PDF without bookmarks -> 'Chapter N' headings")
t, ch = docparse.parse_bytes(make_docx(), "history.docx")
check(t == "History Notes" and [c["title"] for c in ch] == ["The Roman Republic", "The Empire"], "DOCX headings -> chapters + title")
check("509 BC | Republic founded" in ch[0]["text"], "DOCX table text kept")
t, ch = docparse.parse_bytes(open(SAMPLE, "rb").read(), "photosynthesis.txt")
check(len(ch) == 3, "TXT 'Chapter N:' headings -> 3 chapters")
try:
    docparse.parse_bytes(b"%PDF-garbage", "bad.pdf")
    check(False, "bad PDF rejected")
except docparse.ParseError:
    check(True, "damaged PDF gives a clear error")

# ------------------------------------------- PPTX + page/slide metadata (Phase 3)
print("PPTX and page/slide metadata (Phase 3)")


def u16(s, start=0, end=None):
    b = s.encode("utf-16-le", "surrogatepass")
    return b[start * 2:(len(b) // 2 if end is None else end) * 2].decode("utf-16-le", "surrogatepass")


t, ch = docparse.parse_bytes(make_pdf_with_bookmarks(), "bio.pdf")
check(ch[0]["page_start"] == 1 and ch[1]["page_start"] == 2, "PDF chapters record the page they start on")
check(all(c["page_end"] >= c["page_start"] for c in ch), "PDF chapter page range is ordered")
check(ch[0]["paragraphs"] and ch[0]["paragraphs"][0]["page"] == 1, "PDF paragraph index records page numbers")

t, pch = docparse.parse_bytes(make_pptx(), "bio.pptx")
check(t == "Biology 101", "PPTX title slide becomes the document title")
check([c["title"] for c in pch] == ["Biology 101", "Cell Structure"], f"PPTX section header starts a chapter: {[c['title'] for c in pch]}")
check(pch[1]["slide_start"] == 2 and pch[1]["slide_end"] == 4, "PPTX chapter records its slide range")
check("The cell is the basic unit of life." in pch[1]["text"], "PPTX slide body text is captured")
check("Remember The Cell" not in pch[1]["text"], "speaker notes are excluded by default")
t, pch_notes = docparse.parse_bytes(make_pptx(), "bio.pptx", include_speaker_notes=True)
check("Remember The Cell" in pch_notes[1]["text"], "speaker notes included when the setting is on")
para = next(p for p in pch[1]["paragraphs"] if p["slide"] == 3)
check(u16(pch[1]["text"], para["start"], para["end"]) == para["text"], "paragraph offsets point at the right text")
check(para["text"].startswith("The Cell"), "paragraph index keeps the slide's own text")
t, td = docparse.parse_bytes(make_docx(), "history.docx")
check(td[0]["page_start"] is None and td[0]["slide_start"] is None, "DOCX chapters carry no page/slide metadata")
try:
    docparse.parse_bytes(b"not a pptx", "bad.pptx")
    check(False, "bad pptx rejected")
except docparse.ParseError:
    check(True, "damaged PPTX gives a clear error")

# ------------------------------------------------- legacy conversion (Phase 3)
print("Legacy .doc/.ppt conversion (Phase 3)")
check(convert.available() in (True, False), "LibreOffice availability can be checked")
try:
    convert.to_modern(b"x", ".doc")
    check(convert.available(), "converting .doc either works (LibreOffice present) or raises")
except convert.ConversionError:
    check(not convert.available(), "missing LibreOffice -> a clear ConversionError")
try:
    convert.to_modern(b"x", ".pdf")
    check(False, "converting an unsupported extension is refused")
except convert.ConversionError:
    check(True, "only legacy Office extensions can be converted")

# ------------------------------------------------- format sniffing (Phase 2)
print("Upload format checks (magic bytes)")
check(storage.sniff(b"%PDF-1.4\n...", "a.pdf")[0] == ".pdf", "real PDF signature accepted")
check(storage.sniff(b"# Title\n\nbody", "notes.md")[0] == ".md", "markdown accepted as text")
check(storage.sniff(make_docx(), "a.docx")[0] == ".docx", "real DOCX package accepted")
check(storage.sniff(make_pptx(), "a.pptx")[0] == ".pptx", "real PPTX package accepted")
_ole = storage._OLE_SIG + b"\x00" * 32 + "WordDocument".encode("utf-16-le") + b"\x00" * 32
check(storage.sniff(_ole, "old.doc")[0] == ".doc", "legacy .doc OLE container accepted")
for bad, fname in [(b"<html>not a pdf", "a.pdf"), (b"PK\x03\x04 broken", "b.docx"),
                   (b"\x00\x01binary", "c.txt"), (b"plain", "d.exe")]:
    try:
        storage.sniff(bad, fname)
        check(False, f"rejected {fname}")
    except storage.FormatError:
        check(True, f"rejected {fname} by content, not name")
check(storage.sanitize_filename("../../etc/pa ss wd.pdf", ".pdf").endswith(".pdf"), "filename is sanitised")
check("/" not in storage.sanitize_filename("../../etc/pa ss wd.pdf", ".pdf"), "directory parts stripped from filename")

# ------------------------------------------------------------ adaptive rules
print("Adaptive difficulty")
short = ai.analyze_text("Plants make food through photosynthesis.")
check(short["level"] == "easy" and ai.plan_question(short, 2) == "true_false", "short simple text -> easy -> true/false")
long_text = ("Because the rate of reaction depends on the concentration of the substrate, however, the enzyme becomes saturated, "
             "which means that additional substrate does not increase the rate. Consequently, the relationship between "
             "concentration and velocity is hyperbolic rather than linear, whereas inhibitors alter the apparent affinity. ") * 3
hard = ai.analyze_text(long_text)
check(hard["level"] == "hard" and ai.plan_question(hard) == "short_answer", "long dense text -> hard -> short answer")
conf = ai.analyze_text(long_text, confused=True)
check(ai.question_level(conf) == "medium" and ai.plan_question(conf, 1) == "mcq", "confusing hard text steps down to MCQ")

# ------------------------------------------ sentence completion unit tests (Phase 5)
print("Sentence completion (Phase 5)")
exp = sentence_completion.expand_to_sentences


def grow(text, needle):
    """Expand the selection `needle` (found by its plain-text position) and return its text."""
    i = text.index(needle)
    a, b = exp(text, i, i + len(needle))
    return u16(text, a, b)


S = "Alpha is one. Beta is two. Gamma is three."
check(grow(S, "Beta is two") == "Beta is two.", "a sentence missing its full stop grows to the stop")
check(grow(S, "Beta is two.") == "Beta is two.", "a whole sentence is left unchanged")
check(grow(S, "eta is two.") == "Beta is two.", "a mid-sentence start moves back to the sentence start")
check(grow(S, "Beta is tw") == "Beta is two.", "a mid-sentence end moves forward to the sentence end")
check(grow(S, "is two. Gamma") == "Beta is two. Gamma is three.", "a selection spanning two sentences keeps both whole")

D = "Pi is 3.14 exactly. Tau is different."
check(grow(D, "14 exactly") == "Pi is 3.14 exactly.", "a decimal point is not a sentence boundary")
check(grow(D, "Tau is different") == "Tau is different.", "the second sentence is found after the decimal")

check(grow("Dr. Smith arrived. He was late.", "Smith arrived") == "Dr. Smith arrived.", "'Dr.' is not a boundary")
check(grow("Mr. and Mrs. Lee arrived. Everyone clapped.", "Lee arrived") == "Mr. and Mrs. Lee arrived.", "'Mr.'/'Mrs.' are not boundaries")
check(grow("Prof. Lee taught us. We learned a lot.", "taught us") == "Prof. Lee taught us.", "'Prof.' is not a boundary")
check(grow("Work by Smith et al. was cited. More follows.", "was cited") == "Work by Smith et al. was cited.", "'et al.' is not a boundary")
check(grow("See Fig. 3 for details. The chart is clear.", "for details") == "See Fig. 3 for details.", "'Fig.' is not a boundary")
check(grow("It was cats vs. dogs in the final. Everyone watched.", "dogs in the final") == "It was cats vs. dogs in the final.", "'vs.' is not a boundary")
check(grow("Bags, shoes, etc. were packed. Then they left.", "were packed") == "Bags, shoes, etc. were packed.", "'etc.' is not a boundary")
check(grow("Small units, i.e. atoms, are basic. They matter.", "atoms, are basic") == "Small units, i.e. atoms, are basic.", "'i.e.' is not a boundary")
check(grow("Use tools, e.g. a hammer, for this. It helps.", "a hammer, for this") == "Use tools, e.g. a hammer, for this.", "'e.g.' is not a boundary")

check(grow("J. R. R. Tolkien wrote it. Fans love it.", "Tolkien wrote") == "J. R. R. Tolkien wrote it.", "initials are not boundaries")
check(grow("He waited... then left. She stayed.", "then left") == "He waited... then left.", "a mid-sentence ellipsis is not a boundary")
check(grow("Wait... Then go.", "go") == "Then go.", "an ellipsis before a new sentence is a boundary")
check(grow("Hmm.. really? Yes indeed.", "really") == "Hmm.. really?", "two dots mid-sentence are not a boundary")

check(grow('He said "Stop right there." Then he left.', "Stop right") == 'He said "Stop right there."', "a closing quote is kept with its sentence")
check(grow("The result (which surprised us) was clear. Next line here.", "surprised us") == "The result (which surprised us) was clear.", "a closing bracket is kept with its sentence")

check(grow("Chapter 1\n\nFirst bullet item. Second item follows.", "bullet item") == "First bullet item.", "a bullet line is its own boundary")
check(grow("Line one\nLine two\nLine three", "Line two") == "Line two", "a newline alone ends a sentence")
check(grow("Photosynthesis\nPlants use light. They make sugar.", "Plants use") == "Plants use light.", "a heading ends at the newline")
check(grow("INTRODUCTION\nThis text explains. It ends now.", "This text") == "This text explains.", "an all-caps heading does not swallow the next line")

check(grow("Watch out! It fell? Then it broke.", "It fell") == "It fell?", "'?' ends a sentence")
check(grow("Watch out! It fell? Then it broke.", "Then it broke") == "Then it broke.", "'!' ends the previous sentence")
check(grow("One thing\u1362 Two things here. Three.", "Two things") == "Two things here.", "the Ethiopic full stop \u1362 ends a sentence")
check(grow("Two things: first, this; second, that. Done now.", "first, this") == "Two things: first, this; second, that.", "':' and ';' are not boundaries")

check(grow("Only one sentence here.", "one sentence") == "Only one sentence here.", "expansion stops at the start/end of the chapter")
check(grow("One.   Two. Three.", "Two") == "Two.", "several spaces after a stop are skipped")

check(exp("Hello world. More.", 5, 5) == (5, 5), "an empty selection is returned unchanged")
check(exp("Hello world. More.", 10, 2) == (10, 2), "an out-of-order selection is returned unchanged")
check(u16("Hello world. More.", *exp("Hello world. More.", -3, 3)) == "Hello world.", "ranges outside the chapter are clamped")

astro = "Hi \U0001F600 there. Next one."
a16 = len(astro[: astro.index("there")].encode("utf-16-le")) // 2   # UTF-16 offset, emoji counts as two
check(u16(astro, *exp(astro, a16, a16 + 5)) == "Hi \U0001F600 there.", "astral characters keep UTF-16 offsets aligned")
astro2 = "Ok \U0001F600 fine. Next."
b16 = len(astro2[: astro2.index("fine")].encode("utf-16-le")) // 2
check(u16(astro2, *exp(astro2, b16, b16 + 4)) == "Ok \U0001F600 fine.", "an astral character inside the sentence is preserved")

# ----------------------------------------- highlight import mapping (Phase 6)
print("Highlight import mapping (Phase 6)")
check(highlight_import.extract(b"anything", ".txt") == [], "text files carry no embedded highlights")
check(highlight_import.extract(b"anything", "md") == [], "markdown carries no embedded highlights")

_ch = [{"id": 1, "text": "Same text here.\n\nSame text here.",
        "paragraphs": [{"start": 0, "end": 15, "page": 1, "slide": None},
                       {"start": 17, "end": 32, "page": 2, "slide": None}],
        "page_start": 1, "page_end": 2, "slide_start": None, "slide_end": None}]
_m = highlight_import.map_highlights([highlight_import.RawHighlight("Same text here.", page=2)], _ch)
check(_m[0]["unmapped"] is False and _m[0]["start"] == 17, "page info picks the right occurrence, not the first")

_m2 = highlight_import.map_highlights([highlight_import.RawHighlight("Nowhere in the text")], _ch)
check(_m2[0]["unmapped"] is True and _m2[0]["chapter_id"] is None and _m2[0]["reason"], "unmappable text is flagged, not dropped")

_ch2 = [{"id": 1, "text": "Alpha   is one.  Beta is two.",
         "paragraphs": [{"start": 0, "end": 29, "page": None, "slide": None}],
         "page_start": None, "page_end": None, "slide_start": None, "slide_end": None}]
_m3 = highlight_import.map_highlights([highlight_import.RawHighlight("Alpha is one.")], _ch2)
check(_m3[0]["unmapped"] is False, "normalised matching absorbs extra whitespace")

# --------------------------------------------------------------- API (demo)
print("API in demo mode")
client = TestClient(main.app)
with client:
    check(client.get("/").status_code == 200, "index page served")
    st = client.get("/api/status").json()
    check(st["live_ai"] is False, "no key -> demo mode")

    # --- registration / login / settings (Phase 1) ---
    check(client.get("/api/documents").status_code == 401, "protected route requires a token")
    reg = client.post("/api/auth/register", json={"email": "A@Example.com", "password": "hunter2hunter2"})
    check(reg.status_code == 200 and reg.json()["user"]["email"] == "a@example.com", "register stores a lower-cased email and returns a token")
    token = reg.json()["token"]
    uid = reg.json()["user"]["id"]
    check(client.post("/api/auth/register", json={"email": "a@example.com", "password": "hunter2hunter2"}).status_code == 409, "duplicate email rejected")
    check(client.post("/api/auth/register", json={"email": "bad-email", "password": "hunter2hunter2"}).status_code == 422, "invalid email rejected")
    check(client.post("/api/auth/register", json={"email": "x@y.com", "password": "short"}).status_code == 422, "short password rejected")
    check(client.post("/api/auth/login", json={"email": "a@example.com", "password": "nope"}).status_code == 401, "wrong password rejected")
    check(client.post("/api/auth/login", json={"email": "a@example.com", "password": "hunter2hunter2"}).status_code == 200, "login returns a token")
    client.headers.update({"Authorization": "Bearer " + token})
    check(client.get("/api/me").json()["user"]["email"] == "a@example.com", "/api/me returns the signed-in user")
    check(client.get("/api/settings").json()["auto_complete_sentences"] is False, "auto-complete defaults off")
    check(client.patch("/api/settings", json={"auto_complete_sentences": True}).json()["auto_complete_sentences"] is True, "settings toggle on")
    check(client.get("/api/settings").json()["auto_complete_sentences"] is True, "settings persisted")
    check(client.patch("/api/settings", json={"auto_complete_sentences": False}).json()["auto_complete_sentences"] is False, "settings toggle off")
    check(client.get("/api/me", headers={"Authorization": "Bearer garbage"}).status_code == 401, "invalid token rejected")

    r = client.post("/api/documents", files={"file": ("photosynthesis.txt", open(SAMPLE, "rb"), "text/plain")})
    check(r.status_code == 200 and len(r.json()["chapters"]) == 3, "upload TXT")
    doc = r.json()
    check(client.post("/api/documents", files={"file": ("x.exe", b"hi", "application/octet-stream")}).status_code == 400, "reject bad file type")
    r = client.post("/api/documents", files={"file": ("bio.pdf", make_pdf_with_bookmarks(), "application/pdf")})
    check(r.status_code == 200 and len(r.json()["chapters"]) == 3, "upload PDF")

    # --- Phase 2: stored originals, de-duplication, page limit ---
    check(doc["status"] == "ready" and doc["source_format"] == "txt" and doc["file_size"] > 0, "upload records status, format and size")
    dup = client.post("/api/documents", files={"file": ("photosynthesis.txt", open(SAMPLE, "rb"), "text/plain")})
    check(dup.status_code == 200 and dup.json()["id"] == doc["id"], "the same bytes are de-duplicated into the existing document")
    dl = client.get(f"/api/documents/{doc['id']}/file")
    check(dl.status_code == 200 and dl.content == open(SAMPLE, "rb").read(), "the original file can be downloaded byte-for-byte")
    check(client.get(f"/api/documents/{doc['id']}/file", headers={"Authorization": "Bearer garbage"}).status_code == 401, "download requires a valid token")
    check(client.post("/api/documents", files={"file": ("fake.pdf", b"just text", "application/pdf")}).status_code == 400, "a text file renamed .pdf is rejected by magic bytes")
    client.patch("/api/settings", json={"max_pages": 1})
    over = client.post("/api/documents", files={"file": ("chem.pdf", make_pdf_headings_only(), "application/pdf")})
    check(over.status_code == 422 and "limit" in over.json()["detail"].lower(), "a PDF over the page limit is rejected with a clear error")
    check(any(d["status"] == "failed" for d in client.get("/api/documents").json()), "a rejected document is kept with status 'failed'")
    client.patch("/api/settings", json={"max_pages": 500})

    # --- Phase 3: PPTX upload, slide metadata and legacy .doc handling ---
    _pptx_mime = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    pp = client.post("/api/documents", files={"file": ("bio.pptx", make_pptx(), _pptx_mime)})
    check(pp.status_code == 200 and pp.json()["source_format"] == "pptx", "upload PPTX")
    pdoc = pp.json()
    check(pdoc["chapters"][1]["slide_start"] == 2 and pdoc["chapters"][1]["slide_end"] == 4, "chapter slide range is stored")
    pc1 = client.get(f"/api/chapters/{pdoc['chapters'][1]['id']}").json()
    check("Remember The Cell" not in pc1["text"], "speaker notes are off by default")
    para_rows = db.get_chapter_paragraphs(pdoc["chapters"][1]["id"])
    check(para_rows and para_rows[0]["slide"] == 2, "paragraph index is stored for highlight mapping")
    check(client.patch("/api/settings", json={"include_speaker_notes": True}).json()["include_speaker_notes"] is True, "speaker-notes setting toggles on")
    pp2 = client.post("/api/documents", files={"file": ("bio2.pptx", make_pptx(label="Biology 102"), _pptx_mime)})
    pp2_ch = client.get(f"/api/chapters/{pp2.json()['chapters'][1]['id']}").json()
    check("Remember The Cell" in pp2_ch["text"], "speaker notes included when the setting is on")
    client.patch("/api/settings", json={"include_speaker_notes": False})
    _fake_doc = storage._OLE_SIG + b"\x00" * 32 + "WordDocument".encode("utf-16-le") + b"\x00" * 32
    legacy = client.post("/api/documents", files={"file": ("old.doc", _fake_doc, "application/msword")})
    check(legacy.status_code == 422 and "libreoffice" in legacy.json()["detail"].lower(), "legacy .doc without a converter gives a clear LibreOffice error")

    c1 = client.get(f"/api/chapters/{doc['chapters'][0]['id']}").json()
    text = c1["text"]
    check(c1["prev_id"] is None and c1["next_id"] == doc["chapters"][1]["id"], "chapter navigation ids")

    def sel(s):
        i = text.index(s)
        return i, i + len(s)

    # three highlights of different sizes in chapter 1
    a0, a1 = sel("It takes place mostly in the leaves.")
    h_short = client.post("/api/highlights", json={"chapter_id": c1["id"], "start": a0 - 1, "end": a1 + 1, "confused": False}).json()
    check(h_short["text"] == "It takes place mostly in the leaves." , "whitespace trimmed from highlight")
    b0, b1 = sel("The overall reaction can be summarised in one line")
    h_conf = client.post("/api/highlights", json={"chapter_id": c1["id"], "start": b0, "end": text.index("oxygen.", b0) + 7, "confused": True}).json()
    check(h_conf["confused"] is True, "highlight marked 'I don't get this'")
    c0, _ = sel("Chlorophyll absorbs light energy")
    h_long = client.post("/api/highlights", json={"chapter_id": c1["id"], "start": c0, "end": text.index("through small pores called stomata.") + 35}).json()
    check(h_long["words"] > 40, "longer highlight stored")
    check(client.post("/api/highlights", json={"chapter_id": c1["id"], "start": a0, "end": a1}).status_code == 409, "overlapping highlight rejected")
    check(client.post("/api/highlights", json={"chapter_id": c1["id"], "start": 5, "end": 6}).status_code == 422, "too-short selection rejected")

    grouped = client.get(f"/api/documents/{doc['id']}/highlights").json()
    check(len(grouped) == 3 and all(g["chapter_title"].startswith("Chapter 1") for g in grouped), "highlights grouped by chapter")

    e = client.post(f"/api/highlights/{h_conf['id']}/explain").json()
    check("Demo mode" in e["explanation"] and e["cached"] is False, "explanation generated")
    check(client.post(f"/api/highlights/{h_conf['id']}/explain").json()["cached"] is True, "explanation cached (no repeat cost)")
    e2 = client.post(f"/api/highlights/{h_short['id']}/explain").json()
    check(client.get(f"/api/documents/{doc['id']}/highlights").json()[0]["confused"] is True, "asking for an explanation marks it confusing")

    g = client.post("/api/questions/generate", json={"chapter_id": c1["id"]}).json()
    check(g["created"] == 3 and g["failed"] == 0, f"generated one question per highlight: {g}")
    qs = client.get(f"/api/questions?document_id={doc['id']}").json()
    check(all("answer" not in q for q in qs), "answers hidden before attempting")
    check(client.post("/api/questions/generate", json={"chapter_id": c1["id"]}).json()["created"] == 0, "no duplicate questions (only_new)")
    kinds = {q["type"] for q in qs}
    print("       question types:", sorted(kinds), "difficulties:", sorted({q['difficulty'] for q in qs}))

    # answer every question correctly / incorrectly
    from db import get_question

    for q in qs:
        row = get_question(q["id"], uid)
        if q["type"] in ("mcq", "true_false"):
            good = client.post(f"/api/questions/{q['id']}/answer", json={"answer": row["answer"]}).json()
            check(good["verdict"] == "correct" and "explanation" in good, f"{q['type']} correct answer graded")
            wrong = [o for o in (q["options"] or ["true", "false"]) if o.lower() != row["answer"].lower()][0]
            check(client.post(f"/api/questions/{q['id']}/answer", json={"answer": wrong}).json()["verdict"] == "incorrect", f"{q['type']} wrong answer graded")
        elif q["type"] == "fill_blank":
            check(client.post(f"/api/questions/{q['id']}/answer", json={"answer": row["answer"].upper()}).json()["verdict"] == "correct", "fill_blank case-insensitive")
            check(client.post(f"/api/questions/{q['id']}/answer", json={"answer": "zzz"}).json()["verdict"] == "incorrect", "fill_blank wrong")
        else:
            r = client.post(f"/api/questions/{q['id']}/answer", json={"answer": row["answer"]}).json()
            check(r["verdict"] == "correct", "short answer graded (demo keyword mode)")
    check(client.post(f"/api/questions/{qs[0]['id']}/answer", json={"answer": "  "}).status_code == 422, "empty answer rejected")
    after = client.get(f"/api/questions?document_id={doc['id']}").json()
    check(all(q["attempt"] and "answer" in q for q in after), "answers revealed after attempting")

    check(client.patch(f"/api/highlights/{h_long['id']}", json={"confused": True}).json()["confused"] is True, "patch highlight")
    check(client.delete(f"/api/highlights/{h_long['id']}").status_code == 200, "delete highlight")
    check(len(client.get(f"/api/documents/{doc['id']}/highlights").json()) == 2, "highlight removed")
    u = client.get("/api/usage").json()
    check(u["today"]["calls"] == 0, "demo mode used zero tokens")

    # non-BMP characters keep offsets aligned (JS counts UTF-16 units)
    emoji_doc = client.post("/api/documents", files={"file": ("m.txt", "Chapter 1\n\nLet 𝑥 be a number. Then 𝑥 + 1 is larger than 𝑥 always.".encode(), "text/plain")}).json()
    ec = client.get(f"/api/chapters/{emoji_doc['chapters'][0]['id']}").json()
    js_text = ec["text"].encode("utf-16-le").decode("utf-16-le")
    js_start = len(ec["text"][: ec["text"].index("Then")].encode("utf-16-le")) // 2
    eh = client.post("/api/highlights", json={"chapter_id": ec["id"], "start": js_start, "end": js_start + 4}).json()
    check(eh["text"] == "Then", "UTF-16 offsets map correctly after math characters")

    # --- Phase 4: highlight edits, filters and merge-on-overlap ---
    p4doc = client.post("/api/documents", files={"file": ("p4.txt",
        b"Chapter 1\n\nAlpha one is first. Beta two is second. Gamma three is third. Delta four is fourth.\n",
        "text/plain")}).json()
    p4ch = client.get(f"/api/chapters/{p4doc['chapters'][0]['id']}").json()
    t4 = p4ch["text"]

    def sel4(s):
        i = t4.index(s)
        return i, i + len(s)

    hx = client.post("/api/highlights", json={"chapter_id": p4ch["id"], "start": sel4("Alpha one is first.")[0],
                                              "end": sel4("Alpha one is first.")[1], "note": "my note", "color": "yellow"}).json()
    check(hx["note"] == "my note" and hx["color"] == "yellow" and hx["source"] == "user", "highlight stores note and colour")
    check(hx["page_number"] is None and hx["slide_number"] is None, "a reader highlight has no page/slide")
    hy = client.post("/api/highlights", json={"chapter_id": p4ch["id"], "start": sel4("Gamma three is third.")[0],
                                              "end": sel4("Gamma three is third.")[1], "note": "gamma note"}).json()
    client.post("/api/highlights", json={"chapter_id": p4ch["id"], "start": sel4("Beta two is second.")[0],
                                         "end": sel4("Beta two is second.")[1], "note": "beta note", "confused": True})
    check(hy["note"] == "gamma note", "a second highlight with a note is stored")

    patched = client.patch(f"/api/highlights/{hx['id']}", json={"note": "edited", "color": "green", "confused": True}).json()
    check(patched["note"] == "edited" and patched["color"] == "green" and patched["confused"] is True, "PATCH edits note, colour and confused")
    check(patched["updated_at"] is not None, "PATCH records updated_at")

    z0, z1 = sel4("Delta four is fourth.")
    moved = client.patch(f"/api/highlights/{hx['id']}", json={"start": z0, "end": z1}).json()
    check(moved["text"] == "Delta four is fourth." and moved["start"] == z0, "PATCH re-adjusts the highlight range")
    check(client.patch(f"/api/highlights/{hx['id']}", json={"start": sel4("Beta two is second.")[0],
                                                            "end": sel4("Beta two is second.")[1]}).status_code == 409,
          "PATCH refuses a range that overlaps another highlight")
    check(client.patch(f"/api/highlights/{hx['id']}", json={"start": z0}).status_code == 422, "PATCH needs both start and end")

    rows4 = client.get(f"/api/documents/{p4doc['id']}/highlights").json()
    check(len(rows4) == 3, "three highlights stored")
    check([r["start"] for r in rows4] == sorted(r["start"] for r in rows4), "default sort is by position")
    check(len(client.get(f"/api/documents/{p4doc['id']}/highlights?confused=true").json()) == 2, "filter by confused")
    check(len(client.get(f"/api/documents/{p4doc['id']}/highlights?source=user").json()) == 3, "filter by source=user")
    check(client.get(f"/api/documents/{p4doc['id']}/highlights?source=imported").json() == [], "filter by source=imported is empty")
    check(len(client.get(f"/api/documents/{p4doc['id']}/highlights?search=Gamma").json()) == 1, "search matches highlight text")
    check(len(client.get(f"/api/documents/{p4doc['id']}/highlights?search=edited").json()) == 1, "search matches the note")
    check(len(client.get(f"/api/documents/{p4doc['id']}/highlights?chapter_id={p4ch['id']}").json()) == 3, "filter by chapter")
    desc = client.get(f"/api/documents/{p4doc['id']}/highlights?sort=position&order=desc").json()
    check(desc[0]["start"] >= desc[-1]["start"], "sort=position order=desc")

    # merge-on-overlap: the code path automatic completion (Phase 5) and import (Phase 6) use
    keep_id = main._store_highlight(p4ch, sel4("Beta two is second.")[0], sel4("Gamma three is third.")[1],
                                    user_id=uid, allow_merge=True)
    rows4b = client.get(f"/api/documents/{p4doc['id']}/highlights").json()
    merged = next(r for r in rows4b if r["id"] == keep_id)
    check(len(rows4b) == 2 and "Beta" in merged["text"] and "Gamma" in merged["text"], "overlapping highlights merge into one union range")
    check("beta note" in (merged["note"] or "") and "gamma note" in (merged["note"] or ""), "merged highlight joins both notes")
    check(merged["confused"] is True, "merged highlight keeps the confused flag")
    check(client.patch(f"/api/highlights/{keep_id}", json={"note": "only"}).json()["note"] == "only", "notes can be rewritten after a merge")

    # --- Phase 5: automatic sentence completion ---
    p5doc = client.post("/api/documents", files={"file": ("p5.txt",
        b"Chapter 1\n\nAlpha one is first. Beta two is second. Gamma three is third.\n",
        "text/plain")}).json()
    p5ch = client.get(f"/api/chapters/{p5doc['chapters'][0]['id']}").json()
    t5 = p5ch["text"]

    def sel5(s):
        i = t5.index(s)
        return i, i + len(s)

    client.patch("/api/settings", json={"auto_complete_sentences": True})
    x0, x1 = sel5("one is")
    hA = client.post("/api/highlights", json={"chapter_id": p5ch["id"], "start": x0, "end": x1}).json()
    check(hA["text"] == "Alpha one is first.", "auto-complete grows a highlight to the whole sentence")
    check(hA["original"] and hA["original"]["text"] == "one is" and hA["original"]["start"] == x0,
          "the exact selection is kept as 'original'")

    y0, y1 = sel5("two is")
    hB = client.post("/api/highlights", json={"chapter_id": p5ch["id"], "start": y0, "end": y1,
                                              "complete_sentences": False}).json()
    check(hB["text"] == "two is" and hB["original"] is None, "complete_sentences=false overrides the setting")

    z0, z1 = sel5("three is")
    client.patch("/api/settings", json={"auto_complete_sentences": False})
    hC = client.post("/api/highlights", json={"chapter_id": p5ch["id"], "start": z0, "end": z1}).json()
    check(hC["text"] == "three is" and hC["original"] is None, "with the setting off the exact selection is stored")

    reverted = client.post(f"/api/highlights/{hA['id']}/revert").json()
    check(reverted["text"] == "one is" and reverted["original"] is None, "revert restores the original selection")
    check(client.post(f"/api/highlights/{hC['id']}/revert").status_code == 422, "revert needs an earlier selection to restore")

    # complete-sentences re-runs over an existing document
    p5b = client.post("/api/documents", files={"file": ("p5b.txt",
        b"Chapter 1\n\nAlpha one is first. Beta two is second.\n", "text/plain")}).json()
    p5bch = client.get(f"/api/chapters/{p5b['chapters'][0]['id']}").json()
    tb = p5bch["text"]
    client.post("/api/highlights", json={"chapter_id": p5bch["id"],
                                         "start": tb.index("one is"), "end": tb.index("one is") + 6})
    client.post("/api/highlights", json={"chapter_id": p5bch["id"],
                                         "start": tb.index("two is"), "end": tb.index("two is") + 6})
    done = client.post(f"/api/documents/{p5b['id']}/complete-sentences").json()
    check(done == {"changed": 2, "merged": 0, "skipped": 0, "total": 2}, f"complete-sentences expands every highlight: {done}")
    again = client.post(f"/api/documents/{p5b['id']}/complete-sentences").json()
    check(again["changed"] == 0 and again["total"] == 2, "re-running completion changes nothing more")
    texts = [h["text"] for h in client.get(f"/api/documents/{p5b['id']}/highlights").json()]
    check(texts == ["Alpha one is first.", "Beta two is second."], "each highlight now spans a whole sentence")

    # two highlights that complete into the same sentence are merged
    p5c = client.post("/api/documents", files={"file": ("p5c.txt",
        b"Chapter 1\n\nAlpha alone is first. Beta two is second. Merge test here.\n", "text/plain")}).json()
    p5cch = client.get(f"/api/chapters/{p5c['chapters'][0]['id']}").json()
    tc = p5cch["text"]
    client.post("/api/highlights", json={"chapter_id": p5cch["id"],
                                         "start": tc.index("Alpha"), "end": tc.index("Alpha") + 5})
    client.post("/api/highlights", json={"chapter_id": p5cch["id"],
                                         "start": tc.index("first"), "end": tc.index("first") + 5})
    merged_doc = client.post(f"/api/documents/{p5c['id']}/complete-sentences").json()
    check(merged_doc["merged"] == 1 and merged_doc["changed"] == 1, f"completion merges highlights that collide: {merged_doc}")
    check(len(client.get(f"/api/documents/{p5c['id']}/highlights").json()) == 1, "the merged highlights are now one")

    # a sentence longer than MAX_HIGHLIGHT_CHARS keeps the exact selection and warns
    big = client.post("/api/documents", files={"file": ("big.txt",
        b"Chapter 1\n\n" + b"x" * 9000, "text/plain")}).json()
    bgch = client.get(f"/api/chapters/{big['chapters'][0]['id']}").json()
    warned = client.post("/api/highlights", json={"chapter_id": bgch["id"], "start": 4000, "end": 4005,
                                                  "complete_sentences": True}).json()
    check(warned["text"] == "xxxxx" and "too long" in (warned.get("warning") or "").lower(),
          "an over-long sentence keeps the exact selection and returns a warning")
    client.patch("/api/settings", json={"auto_complete_sentences": False})

    # --- Phase 6: highlights already marked inside an uploaded file ---
    _docx_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    hp = client.post("/api/documents", files={"file": ("marked.pdf", make_pdf_with_highlight(), "application/pdf")}).json()
    check(hp["import"]["found"] == 1 and hp["import"]["imported"] == 1, f"PDF highlight annotation imported on upload: {hp.get('import')}")
    hp_rows = client.get(f"/api/documents/{hp['id']}/highlights?source=imported").json()
    check(len(hp_rows) == 1 and "basic unit of life" in hp_rows[0]["text"], "imported PDF highlight covers the marked text")
    check(hp_rows[0]["page_number"] == 1 and hp_rows[0]["source"] == "imported", "imported PDF highlight records page + source")
    again = client.post(f"/api/documents/{hp['id']}/import-highlights").json()
    check(again["imported"] == 0 and again["skipped"] == 1, f"re-importing the same PDF adds nothing: {again}")
    check(len(client.get(f"/api/documents/{hp['id']}/highlights").json()) == 1, "no duplicate highlight after a re-import")

    hd = client.post("/api/documents", files={"file": ("marked.docx", make_docx_with_highlight(), _docx_mime)}).json()
    check(hd["import"]["found"] == 1, "DOCX highlighted run is detected")
    hd_rows = client.get(f"/api/documents/{hd['id']}/highlights").json()
    check(len(hd_rows) == 1 and hd_rows[0]["text"] == "basic unit of life", "imported DOCX highlight maps to the marked run")
    check(hd_rows[0]["color"] == "yellow" and hd_rows[0]["source"] == "imported", "imported DOCX highlight keeps its colour")

    hx = client.post("/api/documents", files={"file": ("marked.pptx", make_pptx_with_highlight(), _pptx_mime)}).json()
    check(hx["import"]["found"] == 1, "PPTX a:highlight run is detected")
    hx_rows = client.get(f"/api/documents/{hx['id']}/highlights").json()
    check(len(hx_rows) == 1 and hx_rows[0]["text"] == "release energy", "imported PPTX highlight covers the marked run")
    check(hx_rows[0]["slide_number"] == 1, "imported PPTX highlight records its slide")

    under = client.post("/api/documents", files={"file": ("under.pdf", make_pdf_with_underline(), "application/pdf")}).json()
    check("import" not in under or under["import"]["found"] == 0, "underline annotations are ignored by default")
    check(client.patch("/api/settings", json={"import_underlines": True}).json()["import_underlines"] is True, "underline-import setting toggles on")
    under2 = client.post("/api/documents", files={"file": ("under2.pdf", make_pdf_with_underline("two"), "application/pdf")}).json()
    check(under2["import"]["found"] == 1, "underline annotations are imported when the setting is on")
    client.patch("/api/settings", json={"import_underlines": False})

    client.patch("/api/settings", json={"auto_complete_sentences": True})
    hc = client.post("/api/documents", files={"file": ("marked3.docx", make_docx_with_highlight("second"), _docx_mime)}).json()
    hc_rows = client.get(f"/api/documents/{hc['id']}/highlights").json()
    check(hc_rows[0]["text"] == "The cell is the basic unit of life and every living thing is made of them.",
          "a partially marked sentence is completed when the setting is on")
    check(hc_rows[0]["original"] and hc_rows[0]["original"]["text"] == "basic unit of life",
          "the originally marked span is kept so it can be reverted")
    client.patch("/api/settings", json={"auto_complete_sentences": False})

    # --- Phase 7: summaries, flashcards and revision packs (demo mode) ---
    sp7 = client.post("/api/documents", files={"file": ("p7.txt",
        b"Chapter 1: Cells\n\nThe cell is the basic unit of life. Every living thing is made of cells. "
        b"Cells carry out the processes that keep an organism alive.\n", "text/plain")}).json()
    sp7ch = client.get(f"/api/chapters/{sp7['chapters'][0]['id']}").json()
    t7 = sp7ch["text"]
    client.post("/api/highlights", json={"chapter_id": sp7ch["id"],
                                        "start": t7.index("basic unit"), "end": t7.index("basic unit") + 10})
    client.post("/api/highlights", json={"chapter_id": sp7ch["id"],
                                        "start": t7.index("processes"), "end": t7.index("processes") + 9,
                                        "confused": True})

    csum = client.post(f"/api/documents/{sp7['id']}/summaries", json={"chapter_id": sp7ch["id"]}).json()
    check(csum["scope"] == "chapter" and csum["summary"] and isinstance(csum["key_points"], list) and csum["key_points"],
          "chapter summary generated with key points")
    check(csum["model"] == "demo", "demo mode is recorded on the summary")
    again = client.post(f"/api/documents/{sp7['id']}/summaries", json={"chapter_id": sp7ch["id"]}).json()
    check(again["id"] == csum["id"], "an existing summary is reused instead of re-generating")
    forced = client.post(f"/api/documents/{sp7['id']}/summaries",
                         json={"chapter_id": sp7ch["id"], "force": True}).json()
    check(forced["id"] != csum["id"], "force regenerates the summary")
    dsum = client.post(f"/api/documents/{sp7['id']}/summaries", json={}).json()
    check(dsum["scope"] == "document" and dsum["chapter_id"] is None and dsum["summary"], "whole-document summary")
    check(len(client.get(f"/api/documents/{sp7['id']}/summaries").json()) >= 2, "saved summaries are listed")

    fc = client.post(f"/api/documents/{sp7['id']}/flashcards", json={}).json()
    check(fc["created"] == 2 and len(fc["flashcards"]) == 2, f"one flashcard per highlight: {fc['created']}")
    check(all(c["front"] and c["back"] for c in fc["flashcards"]), "flashcards have a front and a back")
    hids = {h["id"] for h in client.get(f"/api/documents/{sp7['id']}/highlights").json()}
    check({c["highlight_id"] for c in fc["flashcards"]} == hids, "flashcards link back to their highlights")
    only = client.post(f"/api/documents/{sp7['id']}/flashcards", json={"only_missing": True}).json()
    check(only["created"] == 0 and only["skipped"] == 2, "only_missing skips highlights that already have a card")
    check(client.delete(f"/api/flashcards/{fc['flashcards'][0]['id']}").json() == {"ok": True}, "a flashcard can be deleted")
    check(len(client.get(f"/api/documents/{sp7['id']}/flashcards").json()) == 1, "the deleted flashcard is gone")

    check(client.get(f"/api/documents/{sp7['id']}/revision-pack").status_code == 404, "no revision pack before one is built")
    pack = client.post(f"/api/documents/{sp7['id']}/revision-pack").json()
    check(pack["summaries"] and pack["flashcards"] and "review" in pack,
          "revision pack bundles summaries, flashcards and a review list")
    check(any(r["confused"] for r in pack["review"]), "the confusing highlight is on the review list")
    check(pack["model"] == "demo", "revision pack records demo mode")
    got = client.get(f"/api/documents/{sp7['id']}/revision-pack").json()
    check(got["id"] == pack["id"], "the saved revision pack is returned on GET")

    # --- per-user isolation: another account must never see or touch this data ---
    client2 = TestClient(main.app)
    with client2:
        reg2 = client2.post("/api/auth/register", json={"email": "b@example.com", "password": "hunter2hunter2"})
        check(reg2.status_code == 200, "a second user can register")
        client2.headers.update({"Authorization": "Bearer " + reg2.json()["token"]})
        check(client2.get("/api/documents").json() == [], "second user's library is empty")
        check(client2.get(f"/api/documents/{doc['id']}").status_code == 404, "second user cannot read the first user's document")
        check(client2.get(f"/api/chapters/{doc['chapters'][0]['id']}").status_code == 404, "second user cannot read the first user's chapter")
        check(client2.get(f"/api/documents/{doc['id']}/highlights").status_code == 404, "second user cannot list the first user's highlights")
        check(client2.post("/api/highlights", json={"chapter_id": doc["chapters"][0]["id"], "start": 0, "end": 5}).status_code == 404, "second user cannot highlight in the first user's chapter")
        check(client2.patch(f"/api/highlights/{h_short['id']}", json={"confused": True}).status_code == 404, "second user cannot edit the first user's highlight")
        check(client2.get(f"/api/documents/{doc['id']}/summaries").status_code == 404, "second user cannot list the first user's summaries")
        check(client2.post(f"/api/documents/{doc['id']}/flashcards", json={}).status_code == 404, "second user cannot build flashcards for the first user's document")
        check(client2.get(f"/api/documents/{doc['id']}/revision-pack").status_code == 404, "second user cannot read the first user's revision pack")
        check(client2.delete(f"/api/documents/{doc['id']}").status_code == 404, "second user cannot delete the first user's document")

    check(client.delete(f"/api/documents/{doc['id']}").status_code == 200, "delete document")
    check(client.get(f"/api/questions?document_id={doc['id']}").json() == [], "questions deleted with document (cascade)")

# -------------------------------------------- live path with a stubbed Claude
print("Live-AI code path (stubbed Claude client)")
config.LIVE_AI = True
calls = []


class Block(types.SimpleNamespace):
    pass


def fake_response(blocks, stop="end_turn", i=500, o=200):
    return types.SimpleNamespace(content=blocks, stop_reason=stop, usage=types.SimpleNamespace(input_tokens=i, output_tokens=o))


class FakeMessages:
    def __init__(self):
        self.mode = "good"

    def create(self, **kw):
        calls.append(kw)
        if kw.get("tools"):
            name = kw["tool_choice"]["name"]
            if name == "submit_questions":
                ids = [int(x) for x in __import__("re").findall(r'<passage id="(\d+)"', kw["messages"][0]["content"])]
                good = [
                    {"highlight_id": ids[0], "type": "mcq", "question": "What pigment absorbs light?", "options": ["A) Chlorophyll", "B) Keratin", "C) Melanin", "D) Insulin"], "answer": "Chlorophyll", "explanation": "Chlorophyll absorbs light."},
                    {"highlight_id": ids[1], "type": "true_false", "question": "Plants release oxygen.", "answer": "True", "explanation": "They do."},
                    {"highlight_id": ids[2], "type": "fill_blank", "question": "Leaves have tiny pores called ______.", "answer": "stomata", "accepted_answers": ["stoma"], "explanation": "Pores = stomata."},
                    {"highlight_id": 999999, "type": "short_answer", "question": "Not requested", "answer": "x", "explanation": "x"},
                    {"highlight_id": ids[0], "type": "short_answer", "question": "dup id", "answer": "x", "explanation": "x"},
                ]
                bad = [{"highlight_id": ids[0], "type": "mcq", "question": "Broken?", "options": ["a", "b"], "answer": "a", "explanation": ""},
                       {"highlight_id": ids[1], "type": "fill_blank", "question": "No blank here", "answer": "x", "explanation": ""}]
                return fake_response([Block(type="tool_use", input={"questions": bad if self.mode == "bad" else good})])
            if name == "submit_summary":
                return fake_response([Block(type="tool_use", input={
                    "summary": "Plants capture light and store it as sugar.",
                    "key_points": ["Chlorophyll absorbs light.", "Plants release oxygen."]})], i=800, o=120)
            if name == "submit_flashcards":
                ids = [int(x) for x in __import__("re").findall(r'<passage id="(\d+)"', kw["messages"][0]["content"])]
                return fake_response([Block(type="tool_use", input={"flashcards": [
                    {"highlight_id": i, "front": f"What does passage {i} say?", "back": "It absorbs light."} for i in ids]})],
                    i=700, o=150)
            return fake_response([Block(type="tool_use", input={"verdict": "partial", "feedback": "You missed the role of light."})], i=300, o=60)
        return fake_response([Block(type="text", text="**Main idea:** plants turn light into sugar.")], i=900, o=150)


fake = types.SimpleNamespace(messages=FakeMessages())
ai._client = fake
db.init_db()

items = []
for k, txt in enumerate(["Chlorophyll absorbs light.", "Plants release oxygen into the air.", "Stomata are tiny pores in leaves."], 1):
    a = ai.analyze_text(txt)
    items.append({"id": 100 + k, "chapter_title": 'Ch "1"', "text": txt, "confused": False, "analysis": a, "level": a["level"], "suggested_type": "true_false"})
out = ai.generate_questions(items)
check(len(out) == 3, "valid model questions accepted, unrequested/duplicate ids dropped")
mcq = next(q for q in out if q["type"] == "mcq")
check(sorted(mcq["options"]) == ["Chlorophyll", "Keratin", "Melanin", "Insulin"] or set(mcq["options"]) == {"Chlorophyll", "Keratin", "Melanin", "Insulin"}, "MCQ letter prefixes stripped")
check(mcq["answer"] == "Chlorophyll" and mcq["answer"] in mcq["options"], "MCQ answer maps to an option")
check(next(q for q in out if q["type"] == "true_false")["answer"] == "true", "true/false normalised")
check(next(q for q in out if q["type"] == "fill_blank")["question"].count("_____") == 1, "blank normalised")
sent = calls[-1]
check(sent["model"] == config.MODEL_QUESTIONS and sent["tool_choice"]["name"] == "submit_questions", "forced tool call with the questions model")
check("suggested_type" in sent["messages"][0]["content"] and "Ch '1'" in sent["messages"][0]["content"], "prompt carries the planned type; quotes escaped")
fake.messages.mode = "bad"
check(ai.generate_questions(items) == [], "malformed model questions are discarded, not saved")
fake.messages.mode = "good"
check("Main idea" in ai.explain("Chlorophyll absorbs light.", "Ch 1", "before", "after"), "explain returns the model text")
check(calls[-1]["model"] == config.MODEL_EXPLAIN and "[HIGHLIGHTED PASSAGE STARTS]" in calls[-1]["messages"][0]["content"], "explain sends passage + context")
g = ai.grade({"type": "short_answer", "question": "Why?", "answer": "Light drives it.", "accepted": [], "source_text": "src"}, "idk")
check(g["verdict"] == "partial" and g["score"] == 0.5 and "light" in g["feedback"], "short answer graded by the grading model")
check(calls[-1]["model"] == config.MODEL_GRADING, "grading uses the grading model")
u = db.usage_summary()
tot = sum(r["input_tokens"] + r["output_tokens"] for r in u["by_operation"])
check(tot > 0 and {r["operation"] for r in u["by_operation"]} == {"questions", "explain", "grading"}, f"tokens recorded per job: {[(r['operation'], r['input_tokens'], r['output_tokens']) for r in u['by_operation']]}")

smm = ai.summarize("Ch 1", "Chlorophyll absorbs light. Plants release oxygen.")
check(smm["summary"] and smm["key_points"] == ["Chlorophyll absorbs light.", "Plants release oxygen."], "summarize returns the model's summary and key points")
check(calls[-1]["model"] == config.MODEL_SUMMARY and calls[-1]["tool_choice"]["name"] == "submit_summary", "summary uses the summary model + tool")
fcs = ai.make_flashcards([{"id": 1, "chapter_title": "Ch 1", "text": "Chlorophyll absorbs light."},
                          {"id": 2, "chapter_title": "Ch 1", "text": "Plants release oxygen."}])
check(len(fcs) == 2 and fcs[0]["highlight_id"] == 1 and fcs[0]["front"] and fcs[0]["back"], "flashcards come back keyed to their passage")
check(calls[-1]["model"] == config.MODEL_FLASHCARDS and calls[-1]["tool_choice"]["name"] == "submit_flashcards", "flashcards use the flashcards model + tool")
check(ai._clip("x" * 100, 10) == "x" * 10 + " …", "long input is clipped to the size limit")
check({"summary", "flashcards"} <= {r["operation"] for r in db.usage_summary()["by_operation"]}, "summary and flashcard calls are recorded in usage")

config.DAILY_TOKEN_LIMIT = 1
try:
    ai.explain("x y z", "c")
    check(False, "budget enforced")
except ai.BudgetExceeded:
    check(True, "daily token limit blocks further AI calls")
config.DAILY_TOKEN_LIMIT = 0

print(f"\nAll {passed} checks passed.")
