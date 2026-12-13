"""StudyLight API server.  Run:  uvicorn main:app   (then open http://127.0.0.1:8000)"""
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import ai
import config
import db
import docparse

CONTEXT_CHARS = 600          # text around a highlight sent along with an explanation request
MAX_HIGHLIGHT_CHARS = 8000   # ~1,200 words
BATCH_SIZE = 6               # highlights per question-generation request
MAX_PER_REQUEST = 30         # cap per "Generate" click, to protect your token budget


@asynccontextmanager
async def lifespan(_app):
    db.init_db()
    yield


app = FastAPI(title="StudyLight", lifespan=lifespan)
STATIC = config.BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# ----------------------------------------------------------------- helpers
def u16len(s):
    """Length in UTF-16 units, which is how JavaScript indexes strings."""
    return len(s.encode("utf-16-le", "surrogatepass")) // 2


def u16slice(s, start, end):
    b = s.encode("utf-16-le", "surrogatepass")
    return b[max(0, start) * 2: max(0, end) * 2].decode("utf-16-le", "surrogatepass")


def run_ai(fn, *args):
    try:
        return fn(*args)
    except ai.BudgetExceeded as e:
        raise HTTPException(429, str(e))
    except ai.AIError as e:
        raise HTTPException(502, str(e))


def verdict(score):
    return "correct" if score >= 1 else "partial" if score > 0 else "incorrect"


def hl_public(r):
    a = ai.analyze_text(r["text"], bool(r["confused"]))
    return {
        "id": r["id"], "chapter_id": r["chapter_id"], "chapter_title": r.get("chapter_title"),
        "chapter_position": r.get("chapter_position"), "start": r["start"], "end": r["end"],
        "text": r["text"], "confused": bool(r["confused"]), "explanation": r["explanation"],
        "question_count": r.get("question_count", 0), "words": a["words"], "level": a["level"],
    }


def q_public(r):
    """The answer is only revealed once the question has been attempted."""
    out = {
        "id": r["id"], "highlight_id": r["highlight_id"], "chapter_id": r["chapter_id"],
        "chapter_title": r["chapter_title"], "chapter_position": r["chapter_position"],
        "type": r["type"], "difficulty": r["difficulty"], "question": r["question"],
        "options": r["options"], "attempt": None,
    }
    if r.get("attempt_id") is not None:
        out["attempt"] = {
            "user_answer": r["user_answer"], "score": r["score"],
            "verdict": verdict(r["score"]), "feedback": r["feedback"] or "",
        }
        out["answer"], out["explanation"], out["source_text"] = r["answer"], r["explanation"], r["source_text"]
    return out


# ------------------------------------------------------------------- pages
@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/status")
def status():
    return {
        "live_ai": config.LIVE_AI,
        "models": {"explain": config.MODEL_EXPLAIN, "questions": config.MODEL_QUESTIONS, "grading": config.MODEL_GRADING},
        "daily_token_limit": config.DAILY_TOKEN_LIMIT,
        "tokens_today": db.tokens_today(),
    }


# --------------------------------------------------------------- documents
@app.post("/api/documents")
async def upload_document(file: UploadFile = File(...)):
    name = file.filename or "document"
    if Path(name).suffix.lower() not in (".pdf", ".docx", ".txt", ".md", ".markdown"):
        raise HTTPException(400, "Unsupported file type. Upload a PDF, DOCX, TXT or MD file.")
    data = await file.read()
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File is too large (max {config.MAX_UPLOAD_MB} MB).")
    try:
        title, chapters = await run_in_threadpool(docparse.parse_bytes, data, name)
    except docparse.ParseError as e:
        raise HTTPException(422, str(e))
    doc_id = db.add_document(title, name, chapters)
    return db.get_document(doc_id)


@app.get("/api/documents")
def list_documents():
    return db.list_documents()


@app.get("/api/documents/{doc_id}")
def get_document(doc_id: int):
    doc = db.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    return doc


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: int):
    if not db.delete_document(doc_id):
        raise HTTPException(404, "Document not found.")
    return {"ok": True}


@app.get("/api/chapters/{chapter_id}")
def get_chapter(chapter_id: int):
    ch = db.get_chapter(chapter_id)
    if not ch:
        raise HTTPException(404, "Chapter not found.")
    return ch


# -------------------------------------------------------------- highlights
class HighlightIn(BaseModel):
    chapter_id: int
    start: int
    end: int
    confused: bool = False


class HighlightPatch(BaseModel):
    confused: Optional[bool] = None


@app.get("/api/documents/{doc_id}/highlights")
def document_highlights(doc_id: int):
    return [hl_public(r) for r in db.highlights_for_document(doc_id)]


@app.post("/api/highlights")
def create_highlight(body: HighlightIn):
    ch = db.get_chapter(body.chapter_id)
    if not ch:
        raise HTTPException(404, "Chapter not found.")
    start, end = max(0, body.start), min(u16len(ch["text"]), body.end)
    if end <= start:
        raise HTTPException(422, "Nothing selected.")
    raw = u16slice(ch["text"], start, end)
    start += len(raw) - len(raw.lstrip())      # trim whitespace from the edges
    end -= len(raw) - len(raw.rstrip())
    text = raw.strip()
    if len(text) < 3:
        raise HTTPException(422, "Select a bit more text.")
    if len(text) > MAX_HIGHLIGHT_CHARS:
        raise HTTPException(422, "That selection is too long (max about 1,200 words). Highlight smaller pieces.")
    if db.find_overlap(ch["id"], start, end):
        raise HTTPException(409, "That selection overlaps an existing highlight. Delete it first, or select only new text.")
    hid = db.add_highlight(ch["id"], start, end, text, body.confused)
    return hl_public(db.get_highlight(hid))


@app.patch("/api/highlights/{hid}")
def patch_highlight(hid: int, body: HighlightPatch):
    if not db.get_highlight(hid):
        raise HTTPException(404, "Highlight not found.")
    if body.confused is not None:
        db.set_confused(hid, body.confused)
    return hl_public(db.get_highlight(hid))


@app.delete("/api/highlights/{hid}")
def delete_highlight(hid: int):
    if not db.delete_highlight(hid):
        raise HTTPException(404, "Highlight not found.")
    return {"ok": True}


@app.post("/api/highlights/{hid}/explain")
def explain_highlight(hid: int, force: bool = False):
    h = db.get_highlight(hid)
    if not h:
        raise HTTPException(404, "Highlight not found.")
    if h["explanation"] and not force:                 # cached: costs no tokens
        return {"explanation": h["explanation"], "cached": True}
    ch = db.get_chapter(h["chapter_id"])
    before = u16slice(ch["text"], h["start"] - CONTEXT_CHARS, h["start"])
    after = u16slice(ch["text"], h["end"], h["end"] + CONTEXT_CHARS)
    text = run_ai(ai.explain, h["text"], ch["title"], before, after)
    db.set_explanation(hid, text)
    return {"explanation": text, "cached": False}


# --------------------------------------------------------------- questions
class GenerateIn(BaseModel):
    document_id: Optional[int] = None
    chapter_id: Optional[int] = None
    highlight_ids: Optional[list[int]] = None
    only_new: bool = True        # skip highlights that already have a question


class AnswerIn(BaseModel):
    answer: str


@app.get("/api/questions")
def list_questions(document_id: int, chapter_id: Optional[int] = None):
    return [q_public(r) for r in db.questions_for_document(document_id, chapter_id)]


@app.post("/api/questions/generate")
def generate_questions(body: GenerateIn):
    if body.highlight_ids:
        rows = db.get_highlights(body.highlight_ids)
    elif body.chapter_id:
        rows = db.highlights_for_chapter(body.chapter_id)
    elif body.document_id:
        rows = db.highlights_for_document(body.document_id)
    else:
        raise HTTPException(400, "Say which highlights to use.")

    skipped = 0
    if body.only_new:
        skipped = sum(1 for r in rows if r["question_count"] > 0)
        rows = [r for r in rows if r["question_count"] == 0]
    if not rows:
        return {"created": 0, "skipped": skipped, "failed": 0, "truncated": False, "warning": None}

    truncated = len(rows) > MAX_PER_REQUEST
    rows = rows[:MAX_PER_REQUEST]

    items = []
    for r in rows:
        analysis = ai.analyze_text(r["text"], bool(r["confused"]))
        items.append({
            "id": r["id"], "chapter_title": r["chapter_title"], "text": r["text"],
            "confused": bool(r["confused"]), "analysis": analysis,
            "level": ai.question_level(analysis), "suggested_type": ai.plan_question(analysis, r["id"]),
        })

    created, warning = 0, None
    for i in range(0, len(items), BATCH_SIZE):
        batch = items[i: i + BATCH_SIZE]
        try:
            questions = ai.generate_questions(batch)
        except (ai.BudgetExceeded, ai.AIError) as e:
            if created == 0:
                raise HTTPException(429 if isinstance(e, ai.BudgetExceeded) else 502, str(e))
            warning = str(e)                           # keep what we already made
            break
        for q in questions:
            db.add_question(q["highlight_id"], q)
            created += 1
    return {"created": created, "skipped": skipped, "failed": len(items) - created if not warning else 0,
            "truncated": truncated, "warning": warning}


@app.post("/api/questions/{qid}/answer")
def answer_question(qid: int, body: AnswerIn):
    q = db.get_question(qid)
    if not q:
        raise HTTPException(404, "Question not found.")
    if not body.answer.strip():
        raise HTTPException(422, "Type an answer first.")
    result = run_ai(ai.grade, q, body.answer)
    db.add_attempt(qid, body.answer.strip(), result["score"], result["feedback"])
    return {**result, "answer": q["answer"], "explanation": q["explanation"], "source_text": q["source_text"]}


# ------------------------------------------------------------------- usage
@app.get("/api/usage")
def usage():
    s = db.usage_summary()
    total_cost, rows = 0.0, []
    priced_all = bool(s["by_operation"])
    for r in s["by_operation"]:
        price = config.PRICES.get(r["model"])
        cost = None
        if price and len(price) == 2:
            cost = (r["input_tokens"] * price[0] + r["output_tokens"] * price[1]) / 1_000_000
            total_cost += cost
        else:
            priced_all = False
        rows.append({**r, "cost_usd": cost})
    return {
        "live_ai": config.LIVE_AI,
        "today": s["today"],
        "daily_token_limit": config.DAILY_TOKEN_LIMIT,
        "by_operation": rows,
        "total_cost_usd": total_cost if priced_all else None,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000)
