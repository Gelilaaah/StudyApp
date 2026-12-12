"""End-to-end checks. Run from the project folder:  python tests/test_app.py
Uses a throwaway database and never calls the real Claude API."""
import io
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["STUDY_DB"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

import ai  # noqa: E402
import config  # noqa: E402
import db  # noqa: E402
import docparse  # noqa: E402
import main  # noqa: E402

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

# --------------------------------------------------------------- API (demo)
print("API in demo mode")
client = TestClient(main.app)
with client:
    check(client.get("/").status_code == 200, "index page served")
    st = client.get("/api/status").json()
    check(st["live_ai"] is False, "no key -> demo mode")

    r = client.post("/api/documents", files={"file": ("photosynthesis.txt", open(SAMPLE, "rb"), "text/plain")})
    check(r.status_code == 200 and len(r.json()["chapters"]) == 3, "upload TXT")
    doc = r.json()
    check(client.post("/api/documents", files={"file": ("x.exe", b"hi", "application/octet-stream")}).status_code == 400, "reject bad file type")
    r = client.post("/api/documents", files={"file": ("bio.pdf", make_pdf_with_bookmarks(), "application/pdf")})
    check(r.status_code == 200 and len(r.json()["chapters"]) == 3, "upload PDF")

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
        row = get_question(q["id"])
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

config.DAILY_TOKEN_LIMIT = 1
try:
    ai.explain("x y z", "c")
    check(False, "budget enforced")
except ai.BudgetExceeded:
    check(True, "daily token limit blocks further AI calls")
config.DAILY_TOKEN_LIMIT = 0

print(f"\nAll {passed} checks passed.")
