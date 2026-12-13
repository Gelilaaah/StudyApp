"""StudyLight API server.  Run:  uvicorn main:app   (then open http://127.0.0.1:8000)"""
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from starlette.concurrency import run_in_threadpool

import ai
import auth
import config
import convert
import db
import docparse
import highlight_import
import sentence_completion
import storage

CONTEXT_CHARS = 600          # text around a highlight sent along with an explanation request
MAX_HIGHLIGHT_CHARS = 8000   # ~1,200 words
BATCH_SIZE = 6               # highlights per question-generation request
MAX_PER_REQUEST = 30         # cap per "Generate" click, to protect your token budget
MAX_FC_PER_REQUEST = 40      # cap for flashcards generated per click
MAX_SUMMARY_CHAPTERS = 24    # chapters summarized in one revision pack

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("studylight")


@asynccontextmanager
async def lifespan(_app):
    db.init_db()
    yield


app = FastAPI(title="StudyLight", lifespan=lifespan)
STATIC = config.BASE_DIR / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


# ------------------------------------------------------------ error handling
# Every error leaves through one of these handlers, so the client always gets the
# same shape:  {"detail": "<message>", "error": {"code": "<code>", "message": "<message>"}}
# `detail` stays a plain string for backwards compatibility with the frontend.
_ERROR_CODES = {
    400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found",
    409: "conflict", 413: "payload_too_large", 422: "unprocessable",
    429: "rate_limited", 500: "server_error", 502: "upstream_error",
}


def _error_payload(status: int, message: str, code: Optional[str] = None) -> dict:
    return {"detail": message,
            "error": {"code": code or _ERROR_CODES.get(status, "error"), "message": message}}


@app.exception_handler(HTTPException)
async def _http_error_handler(_request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content=_error_payload(exc.status_code, str(exc.detail)))


@app.exception_handler(RequestValidationError)
async def _validation_error_handler(_request: Request, exc: RequestValidationError):
    """Turn Pydantic's list of field errors into one readable sentence."""
    parts = []
    for e in exc.errors():
        loc = ".".join(str(p) for p in e.get("loc", ()) if p not in ("body", "query", "path"))
        parts.append(f"{loc}: {e.get('msg')}" if loc else str(e.get("msg")))
    message = "Invalid request. " + "; ".join(parts)
    body = _error_payload(422, message, code="validation_error")
    body["errors"] = jsonable_encoder(exc.errors())
    return JSONResponse(status_code=422, content=body)


@app.exception_handler(Exception)
async def _unhandled_error_handler(_request: Request, exc: Exception):
    log.exception("unhandled error: %s", exc)
    return JSONResponse(status_code=500, content=_error_payload(500, "Something went wrong on the server."))


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """One log line per request: method, path, status and how long it took."""
    started = time.perf_counter()
    response = await call_next(request)
    log.info("%s %s -> %s (%.0f ms)", request.method, request.url.path,
             response.status_code, (time.perf_counter() - started) * 1000)
    return response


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
        "chapter_position": r.get("chapter_position"), "document_id": r.get("document_id"),
        "start": r["start"], "end": r["end"], "text": r["text"], "confused": bool(r["confused"]),
        "explanation": r["explanation"], "question_count": r.get("question_count", 0),
        "source": r.get("source") or "user", "note": r.get("note"), "color": r.get("color"),
        "page_number": r.get("page_number"), "slide_number": r.get("slide_number"),
        "created_at": r.get("created_at"), "updated_at": r.get("updated_at"),
        "original": ({"start": r["original_start"], "end": r["original_end"], "text": r.get("original_text")}
                     if r.get("original_start") is not None else None),
        "words": a["words"], "level": a["level"],
    }


def _join_notes(*notes):
    """Merge several notes into one, dropping blanks and repeated lines."""
    seen, parts = set(), []
    for note in notes:
        for line in (note or "").splitlines():
            line = line.strip()
            if line and line not in seen:
                seen.add(line)
                parts.append(line)
    return "\n".join(parts) or None


def _store_highlight(ch, start, end, *, user_id, confused=False, source="user", note=None,
                     color=None, page_number=None, slide_number=None, original_start=None,
                     original_end=None, original_text=None, allow_merge=False):
    """Store a highlight covering [start, end) of chapter `ch`.

    Without `allow_merge` an overlap raises 409, which is the rule for reader-made
    highlights. With `allow_merge` (used by automatic sentence completion and by
    highlight import) the overlapping highlights are collapsed into one: the union
    range is stored on the oldest row so nothing the reader wrote is lost, and the
    other rows are deleted. Returns the surviving highlight id.
    """
    rows = db.find_overlaps(ch["id"], start, end)
    if rows and not allow_merge:
        raise HTTPException(409, "That selection overlaps an existing highlight. Delete it first, or select only new text.")
    if not rows:
        return db.add_highlight(
            ch["id"], start, end, u16slice(ch["text"], start, end), confused, user_id=user_id,
            source=source, original_start=original_start, original_end=original_end,
            original_text=original_text, page_number=page_number, slide_number=slide_number,
            note=note, color=color,
        )
    # Grow the range until it no longer overlaps anything, so a cascade of
    # neighbours is swallowed into a single highlight too.
    known = {r["id"] for r in rows}
    while True:
        fresh = [r for r in db.find_overlaps(ch["id"], start, end) if r["id"] not in known]
        if not fresh:
            break
        rows.extend(fresh)
        known.update(r["id"] for r in fresh)
        start = min([start] + [r["start_pos"] for r in fresh])
        end = max([end] + [r["end_pos"] for r in fresh])
    rows.sort(key=lambda r: (r["created_at"] or "", r["id"]))
    keep, drop = rows[0], [r["id"] for r in rows[1:]]
    db.merge_highlights(
        keep["id"], drop, start, end, u16slice(ch["text"], start, end),
        confused or any(r["confused"] for r in rows), source,
        note=_join_notes(note, *[r["note"] for r in rows]),
        color=color or keep["color"],
        page_number=page_number if page_number is not None else keep["page_number"],
        slide_number=slide_number if slide_number is not None else keep["slide_number"],
        original_start=original_start if original_start is not None else keep["original_start"],
        original_end=original_end if original_end is not None else keep["original_end"],
        original_text=original_text if original_text is not None else keep["original_text"],
    )
    return keep["id"]


def _mapping_chapters(doc_id, user_id):
    """A stored document's chapters, shaped for highlight_import.map_highlights.

    Each chapter carries its text, page/slide range and paragraph index. The DB
    stores paragraph offsets as start_pos/end_pos; the mapper wants start/end.
    """
    doc = db.get_document(doc_id, user_id)
    if not doc:
        return []
    out = []
    for c in doc["chapters"]:
        full = db.get_chapter(c["id"], user_id)
        if not full:
            continue
        full["paragraphs"] = [
            {"start": p["start_pos"], "end": p["end_pos"], "page": p["page"], "slide": p["slide"]}
            for p in db.get_chapter_paragraphs(c["id"])
        ]
        out.append(full)
    return out


def _import_highlights(doc_id, user_id, data, ext, settings):
    """Detect, map and store the highlights already marked inside a file.

    Returns a summary of how many marked spans were found, imported as new rows,
    merged into an overlapping highlight, or skipped as duplicates, plus the
    spans that could not be mapped back to the parsed text. Re-importing the same
    file is idempotent: an identical span is skipped rather than stored twice.
    """
    try:
        raws = highlight_import.extract(data, ext, bool(settings["import_underlines"]))
    except highlight_import.ExtractError as e:
        return {"found": 0, "imported": 0, "merged": 0, "skipped": 0, "unmapped": [], "warning": str(e)}
    if not raws:
        return {"found": 0, "imported": 0, "merged": 0, "skipped": 0, "unmapped": [], "warning": None}
    complete = bool(settings["auto_complete_sentences"])
    mapped = highlight_import.map_highlights(raws, _mapping_chapters(doc_id, user_id))
    imported = merged = skipped = 0
    unmapped = []
    for m in mapped:
        if m["unmapped"] or m["chapter_id"] is None:
            unmapped.append({"text": m["text"], "page_number": m["page_number"],
                             "slide_number": m["slide_number"], "reason": m["reason"]})
            continue
        ch = db.get_chapter(m["chapter_id"], user_id)
        if not ch:
            skipped += 1
            continue
        start, end = m["start"], m["end"]
        if end <= start:
            skipped += 1
            continue
        # Optional sentence completion, exactly as the reader path does it; the
        # original marked span is remembered so it can be reverted.
        o_start = o_end = o_text = None
        if complete:
            n_start, n_end = sentence_completion.expand_to_sentences(ch["text"], start, end)
            if (n_start, n_end) != (start, end):
                expanded = u16slice(ch["text"], n_start, n_end).strip()
                if expanded and u16len(expanded) <= MAX_HIGHLIGHT_CHARS:
                    o_start, o_end, o_text = start, end, u16slice(ch["text"], start, end)
                    start, end = n_start, n_end
        overlap = db.find_overlaps(ch["id"], start, end)
        if any(r["start_pos"] == start and r["end_pos"] == end for r in overlap):
            skipped += 1                       # this exact span has been imported already
            continue
        _store_highlight(
            ch, start, end, user_id=user_id, source="imported",
            color=m.get("color"), page_number=m.get("page_number"),
            slide_number=m.get("slide_number"),
            original_start=o_start, original_end=o_end, original_text=o_text,
            allow_merge=True,                  # an import may land on a reader highlight: merge
        )
        if overlap:
            merged += 1
        else:
            imported += 1
    return {"found": len(raws), "imported": imported, "merged": merged,
            "skipped": skipped, "unmapped": unmapped, "warning": None}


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


# --------------------------------------------------------- response models
# These describe the JSON each endpoint returns, so the API is self-describing
# (and appears in /docs). Every model allows extra fields, so a model never
# silently drops something an endpoint adds beyond what is listed here.
class _Resp(BaseModel):
    model_config = ConfigDict(extra="allow")


class StatusOut(_Resp):
    live_ai: bool
    models: dict[str, str]
    daily_token_limit: int
    tokens_today: int
    legacy_conversion: Optional[bool] = None


class UserOut(_Resp):
    id: int
    email: str
    created_at: Optional[str] = None


class SettingsOut(_Resp):
    auto_complete_sentences: bool
    include_speaker_notes: bool
    import_underlines: bool
    max_pages: int


class AuthOut(_Resp):
    token: str
    user: UserOut
    settings: SettingsOut


class MeOut(_Resp):
    user: UserOut
    settings: SettingsOut


class ChapterBrief(_Resp):
    id: int
    position: int
    title: str
    word_count: int
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    slide_start: Optional[int] = None
    slide_end: Optional[int] = None
    highlight_count: Optional[int] = None
    confused_count: Optional[int] = None


class DocumentBrief(_Resp):
    id: int
    title: str
    status: str
    filename: Optional[str] = None
    source_format: Optional[str] = None
    created_at: Optional[str] = None
    chapter_count: Optional[int] = None
    highlight_count: Optional[int] = None


class DocumentOut(_Resp):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: int
    title: str
    status: str
    filename: Optional[str] = None
    error_message: Optional[str] = None
    source_format: Optional[str] = None
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    sha256: Optional[str] = None
    created_at: Optional[str] = None
    chapters: list[ChapterBrief] = []
    # `import` (the uploaded-file highlight summary) is added only when the file
    # carried highlights; it passes through untouched thanks to extra="allow".


class ChapterOut(_Resp):
    id: int
    document_id: int
    position: int
    title: str
    text: str
    word_count: int
    prev_id: Optional[int] = None
    next_id: Optional[int] = None
    total: Optional[int] = None


class OriginalRange(_Resp):
    start: int
    end: int
    text: Optional[str] = None


class HighlightOut(_Resp):
    id: int
    chapter_id: int
    start: int
    end: int
    text: str
    confused: bool
    chapter_title: Optional[str] = None
    chapter_position: Optional[int] = None
    document_id: Optional[int] = None
    explanation: Optional[str] = None
    question_count: int = 0
    source: str = "user"
    note: Optional[str] = None
    color: Optional[str] = None
    page_number: Optional[int] = None
    slide_number: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    original: Optional[OriginalRange] = None
    words: Optional[int] = None
    level: Optional[str] = None


class AttemptOut(_Resp):
    verdict: str
    user_answer: Optional[str] = None
    score: Optional[float] = None
    feedback: str = ""


class QuestionOut(_Resp):
    id: int
    highlight_id: int
    chapter_id: int
    type: str
    difficulty: str
    question: str
    chapter_title: Optional[str] = None
    chapter_position: Optional[int] = None
    options: list = []
    attempt: Optional[AttemptOut] = None
    # answer / explanation / source_text are only added once the question has been
    # attempted; they pass through untouched thanks to extra="allow".


class CountOut(_Resp):
    created: int
    skipped: int
    failed: Optional[int] = None
    truncated: bool = False
    warning: Optional[str] = None


class AnswerResult(_Resp):
    verdict: str
    score: Optional[float] = None
    feedback: str = ""
    answer: Optional[str] = None
    explanation: Optional[str] = None
    source_text: Optional[str] = None


class ImportResult(_Resp):
    found: int
    imported: int
    merged: int
    skipped: int
    unmapped: list = []
    warning: Optional[str] = None


class CompletionOut(_Resp):
    changed: int
    merged: int
    skipped: int
    total: int


class ExplainOut(_Resp):
    explanation: str
    cached: bool


class SummaryOut(_Resp):
    id: int
    document_id: int
    scope: str
    summary: str
    chapter_id: Optional[int] = None
    title: Optional[str] = None
    key_points: list = []
    word_count: Optional[int] = None
    model: Optional[str] = None
    created_at: Optional[str] = None


class FlashcardOut(_Resp):
    id: int
    document_id: int
    front: str
    back: str
    chapter_id: Optional[int] = None
    chapter_title: Optional[str] = None
    highlight_id: Optional[int] = None
    created_at: Optional[str] = None


class FlashcardBatch(_Resp):
    created: int
    skipped: int
    truncated: bool = False
    warning: Optional[str] = None
    flashcards: list[FlashcardOut] = []


class ReviewItem(_Resp):
    highlight_id: int
    text: str
    chapter_id: Optional[int] = None
    chapter_title: Optional[str] = None
    confused: bool = False
    has_question: bool = False


class RevisionPackOut(_Resp):
    document_id: int
    title: str
    live_ai: bool
    model: Optional[str] = None
    summaries: list[SummaryOut] = []
    flashcards: list[FlashcardOut] = []
    review: list[ReviewItem] = []
    id: Optional[int] = None
    created_at: Optional[str] = None


class OkOut(_Resp):
    ok: bool


class UsageRow(_Resp):
    operation: str
    model: str
    calls: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    cost_usd: Optional[float] = None


class UsageOut(_Resp):
    live_ai: bool
    daily_token_limit: int
    today: Optional[dict] = None
    by_operation: list[UsageRow] = []
    total_cost_usd: Optional[float] = None


# ------------------------------------------------------------------- pages
@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/status", response_model=StatusOut)
def status():
    return {
        "live_ai": config.LIVE_AI,
        "models": {"explain": config.MODEL_EXPLAIN, "questions": config.MODEL_QUESTIONS,
                   "grading": config.MODEL_GRADING, "summary": config.MODEL_SUMMARY,
                   "flashcards": config.MODEL_FLASHCARDS},
        "daily_token_limit": config.DAILY_TOKEN_LIMIT,
        "tokens_today": db.tokens_today(),
        "legacy_conversion": convert.available(),   # LibreOffice present -> .doc/.ppt can be converted
    }


# --------------------------------------------------------------------- auth
def _user_public(user):
    return {"id": user["id"], "email": user["email"], "created_at": user.get("created_at")}


def _settings_public(s):
    return {
        "auto_complete_sentences": bool(s["auto_complete_sentences"]),
        "include_speaker_notes": bool(s["include_speaker_notes"]),
        "import_underlines": bool(s["import_underlines"]),
        "max_pages": s["max_pages"],
    }


class Credentials(BaseModel):
    email: str
    password: str


@app.post("/api/auth/register", response_model=AuthOut)
def register(body: Credentials):
    """Create an account and return a token, so the caller is signed in immediately."""
    email = body.email.strip().lower()
    if "@" not in email or len(email) > 254 or email.startswith("@") or email.endswith("@"):
        raise HTTPException(422, "Enter a valid email address.")
    if len(body.password) < auth.MIN_PASSWORD_LEN:
        raise HTTPException(422, f"Password must be at least {auth.MIN_PASSWORD_LEN} characters.")
    if db.get_user_by_email(email):
        raise HTTPException(409, "That email is already registered.")
    user_id = db.create_user(email, auth.hash_password(body.password))
    log.info("registered user %s", email)
    return {
        "token": auth.create_token(user_id),
        "user": _user_public(db.get_user(user_id)),
        "settings": _settings_public(db.get_settings(user_id)),
    }


@app.post("/api/auth/login", response_model=AuthOut)
def login(body: Credentials):
    email = body.email.strip().lower()
    user = db.get_user_by_email(email)
    if not user or not auth.verify_password(body.password, user["password_hash"]):
        raise HTTPException(401, "Wrong email or password.")
    return {
        "token": auth.create_token(user["id"]),
        "user": _user_public(user),
        "settings": _settings_public(db.get_settings(user["id"])),
    }


@app.get("/api/me", response_model=MeOut)
def me(user: dict = Depends(auth.get_current_user)):
    return {"user": _user_public(user), "settings": _settings_public(db.get_settings(user["id"]))}


class SettingsPatch(BaseModel):
    auto_complete_sentences: Optional[bool] = None
    include_speaker_notes: Optional[bool] = None
    import_underlines: Optional[bool] = None
    max_pages: Optional[int] = None


@app.get("/api/settings", response_model=SettingsOut)
def get_settings(user: dict = Depends(auth.get_current_user)):
    return _settings_public(db.get_settings(user["id"]))


@app.patch("/api/settings", response_model=SettingsOut)
def patch_settings(body: SettingsPatch, user: dict = Depends(auth.get_current_user)):
    if body.max_pages is not None and not (1 <= body.max_pages <= 100000):
        raise HTTPException(422, "max_pages must be between 1 and 100000.")
    return _settings_public(db.update_settings(user["id"], body.model_dump(exclude_none=True)))


def _ensure_document_visible(doc_id: int, user_id: int) -> None:
    """404 for another user's document. A deleted or unknown id is left to the
    caller, which returns an empty result (keeps the cascade-delete contract)."""
    if db.get_document(doc_id, user_id):
        return
    if db.document_exists(doc_id):
        raise HTTPException(404, "Document not found.")


# --------------------------------------------------------------- documents
@app.post("/api/documents", response_model=DocumentOut)
async def upload_document(file: UploadFile = File(...), user: dict = Depends(auth.get_current_user)):
    """Validate the upload, keep the original on disk, and parse it into chapters.

    The document row is created as 'processing' before parsing so a crash leaves
    a visible failed document instead of a silent gap.
    """
    name = file.filename or "document"
    data = await file.read()
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File is too large (max {config.MAX_UPLOAD_MB} MB).")
    try:
        ext, mime = storage.sniff(data, name)
    except storage.FormatError as e:
        raise HTTPException(400, str(e))

    digest = storage.sha256(data)
    existing = db.find_document_by_sha(user["id"], digest)
    if existing and existing["status"] == "ready":
        log.info("duplicate upload for user %s -> document %s", user["id"], existing["id"])
        return db.get_document(existing["id"], user["id"])

    filename = storage.sanitize_filename(name, ext)
    path = storage.save_upload(user["id"], data, ext)
    doc_id = db.create_document(
        user["id"], title=Path(filename).stem, filename=filename, file_path=str(path),
        mime_type=mime, file_size=len(data), sha256_hex=digest,
        source_format=ext.lstrip("."), status="processing",
    )
    settings = db.get_settings(user["id"])
    try:
        # Legacy .doc/.ppt are OLE2 containers the modern parsers cannot read:
        # convert them to .docx/.pptx with LibreOffice first, then reuse the
        # existing parsers. The original upload is still what we store on disk.
        parse_data, parse_name = data, filename
        if ext in (".doc", ".ppt"):
            parse_data, new_ext = await run_in_threadpool(convert.to_modern, data, ext)
            parse_name = Path(filename).with_suffix(new_ext).name
        title, chapters = await run_in_threadpool(
            docparse.parse_bytes, parse_data, parse_name,
            settings["max_pages"], bool(settings["include_speaker_notes"]),
        )
    except convert.ConversionError as e:
        db.set_document_status(doc_id, "failed", str(e))
        raise HTTPException(422, str(e))
    except docparse.ParseError as e:
        db.set_document_status(doc_id, "failed", str(e))
        raise HTTPException(422, str(e))
    except Exception:
        log.exception("unexpected parse failure for document %s", doc_id)
        db.set_document_status(doc_id, "failed", "Unexpected error while reading this file.")
        raise HTTPException(422, "Could not read this file. It may be damaged or in an unusual format.")
    db.complete_document(doc_id, title, chapters)
    log.info("document %s ready (%s chapters, %s bytes)", doc_id, len(chapters), len(data))
    out = db.get_document(doc_id, user["id"])
    # Pull in any highlights the file already carried (PDF annotations, Word /
    # PowerPoint highlight marks). Formats without that concept simply report zero.
    summary = _import_highlights(doc_id, user["id"], data, ext, settings)
    if summary["found"] or summary["unmapped"] or summary["warning"]:
        out["import"] = summary
    return out


@app.get("/api/documents", response_model=list[DocumentBrief])
def list_documents(user: dict = Depends(auth.get_current_user)):
    return db.list_documents(user["id"])


@app.get("/api/documents/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, user: dict = Depends(auth.get_current_user)):
    doc = db.get_document(doc_id, user["id"])
    if not doc:
        raise HTTPException(404, "Document not found.")
    return doc


@app.get("/api/documents/{doc_id}/file")
def download_document(doc_id: int, user: dict = Depends(auth.get_current_user)):
    """Send back the original file exactly as it was uploaded."""
    row = db.get_document_file(doc_id, user["id"])
    if not row or not row.get("file_path"):
        raise HTTPException(404, "Document not found.")
    path = Path(row["file_path"])
    if not path.exists():
        raise HTTPException(404, "The stored copy of this file is missing.")
    return FileResponse(path, media_type=row.get("mime_type") or "application/octet-stream",
                        filename=row.get("filename") or path.name)


@app.delete("/api/documents/{doc_id}", response_model=OkOut)
def delete_document(doc_id: int, user: dict = Depends(auth.get_current_user)):
    row = db.get_document_file(doc_id, user["id"])
    if not db.delete_document(doc_id, user["id"]):
        raise HTTPException(404, "Document not found.")
    if row:
        storage.delete_upload(row.get("file_path"))
    return {"ok": True}


@app.get("/api/chapters/{chapter_id}", response_model=ChapterOut)
def get_chapter(chapter_id: int, user: dict = Depends(auth.get_current_user)):
    ch = db.get_chapter(chapter_id, user["id"])
    if not ch:
        raise HTTPException(404, "Chapter not found.")
    return ch


@app.post("/api/documents/{doc_id}/import-highlights", response_model=ImportResult)
def import_document_highlights(doc_id: int, user: dict = Depends(auth.get_current_user)):
    """Re-scan a stored document for highlights that were already marked in it."""
    row = db.get_document_file(doc_id, user["id"])
    if not row:
        raise HTTPException(404, "Document not found.")
    path = Path(row["file_path"]) if row.get("file_path") else None
    if not path or not path.exists():
        raise HTTPException(404, "The stored copy of this file is missing.")
    ext = "." + (row.get("source_format") or path.suffix.lstrip("."))
    return _import_highlights(doc_id, user["id"], path.read_bytes(), ext, db.get_settings(user["id"]))


# -------------------------------------------------------------- highlights
class HighlightIn(BaseModel):
    chapter_id: int
    start: int
    end: int
    confused: bool = False
    note: Optional[str] = None
    color: Optional[str] = None
    complete_sentences: Optional[bool] = None    # overrides the user's setting for this request


class HighlightPatch(BaseModel):
    confused: Optional[bool] = None
    note: Optional[str] = None
    color: Optional[str] = None
    start: Optional[int] = None      # re-adjust the range; send start and end together
    end: Optional[int] = None


@app.get("/api/documents/{doc_id}/highlights", response_model=list[HighlightOut])
def document_highlights(doc_id: int, chapter_id: Optional[int] = None, source: Optional[str] = None,
                        confused: Optional[bool] = None, search: Optional[str] = None,
                        sort: str = "position", order: str = "asc",
                        user: dict = Depends(auth.get_current_user)):
    """List a document's highlights, optionally filtered and sorted."""
    _ensure_document_visible(doc_id, user["id"])
    rows = db.highlights_for_document(doc_id, user["id"], chapter_id=chapter_id, source=source,
                                      confused=confused, search=search, sort=sort, order=order)
    return [hl_public(r) for r in rows]


def _trim_range(ch: dict, start: int, end: int):
    """Clamp a [start, end) selection to the chapter and trim edge whitespace."""
    start, end = max(0, start), min(u16len(ch["text"]), end)
    if end <= start:
        raise HTTPException(422, "Nothing selected.")
    raw = u16slice(ch["text"], start, end)
    start += len(raw) - len(raw.lstrip())
    end -= len(raw) - len(raw.rstrip())
    text = raw.strip()
    if len(text) < 3:
        raise HTTPException(422, "Select a bit more text.")
    if len(text) > MAX_HIGHLIGHT_CHARS:
        raise HTTPException(422, "That selection is too long (max about 1,200 words). Highlight smaller pieces.")
    return start, end, text


def _maybe_complete(ch, start, end, text, complete):
    """Grow [start, end) to whole sentences when `complete` is set.

    Returns (start, end, text, warning). The expansion is dropped (with a
    warning) if the whole sentences are longer than MAX_HIGHLIGHT_CHARS, so a
    highlight never balloons past the size the rest of the app expects.
    """
    if not complete:
        return start, end, text, None
    new_start, new_end = sentence_completion.expand_to_sentences(ch["text"], start, end)
    if (new_start, new_end) == (start, end):
        return start, end, text, None
    expanded = u16slice(ch["text"], new_start, new_end).strip()
    if u16len(expanded) > MAX_HIGHLIGHT_CHARS:
        return start, end, text, "The full sentences are too long (max about 1,200 words), so the exact selection was kept."
    return new_start, new_end, expanded, None


@app.post("/api/highlights", response_model=HighlightOut)
def create_highlight(body: HighlightIn, user: dict = Depends(auth.get_current_user)):
    ch = db.get_chapter(body.chapter_id, user["id"])
    if not ch:
        raise HTTPException(404, "Chapter not found.")
    start, end, text = _trim_range(ch, body.start, body.end)
    complete = body.complete_sentences
    if complete is None:
        complete = bool(db.get_settings(user["id"])["auto_complete_sentences"])
    new_start, new_end, new_text, warning = _maybe_complete(ch, start, end, text, complete)
    changed = (new_start, new_end) != (start, end)
    hid = _store_highlight(
        ch, new_start, new_end, user_id=user["id"], confused=body.confused,
        note=body.note, color=body.color,
        original_start=start if changed else None,
        original_end=end if changed else None,
        original_text=text if changed else None,
        allow_merge=bool(complete),   # completion may collide with a neighbour; then merge
    )
    out = hl_public(db.get_highlight(hid, user["id"]))
    if warning:
        out["warning"] = warning
    return out


@app.patch("/api/highlights/{hid}", response_model=HighlightOut)
def patch_highlight(hid: int, body: HighlightPatch, user: dict = Depends(auth.get_current_user)):
    h = db.get_highlight(hid, user["id"])
    if not h:
        raise HTTPException(404, "Highlight not found.")
    changes = {}
    if body.confused is not None:
        changes["confused"] = body.confused
    if body.note is not None:
        changes["note"] = body.note
    if body.color is not None:
        changes["color"] = body.color
    if (body.start is None) != (body.end is None):
        raise HTTPException(422, "Send both start and end to move a highlight.")
    if body.start is not None and body.end is not None:
        ch = db.get_chapter(h["chapter_id"], user["id"])
        start, end, text = _trim_range(ch, body.start, body.end)
        if db.find_overlaps(ch["id"], start, end, exclude_id=hid):
            raise HTTPException(409, "That range overlaps another highlight. Move it so the two do not overlap.")
        changes.update({"start": start, "end": end, "text": text})
    if changes:
        db.update_highlight(hid, user["id"], changes)
    return hl_public(db.get_highlight(hid, user["id"]))


@app.post("/api/highlights/{hid}/revert", response_model=HighlightOut)
def revert_highlight(hid: int, user: dict = Depends(auth.get_current_user)):
    """Restore the reader's original, un-completed selection."""
    h = db.get_highlight(hid, user["id"])
    if not h:
        raise HTTPException(404, "Highlight not found.")
    if h.get("original_start") is None:
        raise HTTPException(422, "This highlight has no earlier selection to restore.")
    ch = db.get_chapter(h["chapter_id"], user["id"])
    start, end = h["original_start"], h["original_end"]
    if db.find_overlaps(ch["id"], start, end, exclude_id=hid):
        raise HTTPException(409, "The original selection now overlaps another highlight.")
    db.update_highlight(hid, user["id"], {
        "start": start, "end": end, "text": u16slice(ch["text"], start, end),
        "original_start": None, "original_end": None, "original_text": None,
    })
    return hl_public(db.get_highlight(hid, user["id"]))


@app.post("/api/documents/{doc_id}/complete-sentences", response_model=CompletionOut)
def complete_document_sentences(doc_id: int, user: dict = Depends(auth.get_current_user)):
    """Re-run sentence completion over every highlight in a document.

    Highlights that grow into a neighbour are merged, matching the create path.
    Highlights whose full sentences are too long are left alone and counted as
    skipped.
    """
    _ensure_document_visible(doc_id, user["id"])
    rows = db.highlights_for_document(doc_id, user["id"])
    done, changed, skipped, merged = set(), 0, 0, 0
    for r in rows:
        if r["id"] in done:
            continue
        done.add(r["id"])
        ch = db.get_chapter(r["chapter_id"], user["id"])
        base_start = r["original_start"] if r["original_start"] is not None else r["start"]
        base_end = r["original_end"] if r["original_end"] is not None else r["end"]
        new_start, new_end = sentence_completion.expand_to_sentences(ch["text"], base_start, base_end)
        text = u16slice(ch["text"], new_start, new_end).strip()
        if new_end <= new_start or u16len(text) > MAX_HIGHLIGHT_CHARS:
            skipped += 1
            continue
        if (new_start, new_end) == (r["start"], r["end"]):
            continue
        others = [o for o in db.find_overlaps(ch["id"], new_start, new_end, exclude_id=r["id"])
                  if o["id"] not in done]
        if not others:
            db.update_highlight(r["id"], user["id"], {
                "start": new_start, "end": new_end, "text": text,
                "original_start": base_start, "original_end": base_end,
                "original_text": r["original_text"] or u16slice(ch["text"], base_start, base_end),
            })
            changed += 1
            continue
        group = others + [r]                       # collapse the collision into one
        group.sort(key=lambda x: (x["created_at"] or "", x["id"]))
        keep = group[0]
        drop = [g["id"] for g in group[1:]]
        union_start = min([new_start] + [o["start_pos"] for o in others])
        union_end = max([new_end] + [o["end_pos"] for o in others])
        db.merge_highlights(
            keep["id"], drop, union_start, union_end, u16slice(ch["text"], union_start, union_end),
            any(g["confused"] for g in group), keep["source"],
            note=_join_notes(*[g["note"] for g in group]), color=keep["color"],
            page_number=keep["page_number"], slide_number=keep["slide_number"],
            original_start=keep["original_start"], original_end=keep["original_end"],
            original_text=keep["original_text"],
        )
        done.update(drop)
        changed += 1
        merged += 1
    return {"changed": changed, "merged": merged, "skipped": skipped, "total": len(rows)}


@app.delete("/api/highlights/{hid}", response_model=OkOut)
def delete_highlight(hid: int, user: dict = Depends(auth.get_current_user)):
    if not db.delete_highlight(hid, user["id"]):
        raise HTTPException(404, "Highlight not found.")
    return {"ok": True}


@app.post("/api/highlights/{hid}/explain", response_model=ExplainOut)
def explain_highlight(hid: int, force: bool = False, user: dict = Depends(auth.get_current_user)):
    h = db.get_highlight(hid, user["id"])
    if not h:
        raise HTTPException(404, "Highlight not found.")
    if h["explanation"] and not force:                 # cached: costs no tokens
        return {"explanation": h["explanation"], "cached": True}
    ch = db.get_chapter(h["chapter_id"], user["id"])
    before = u16slice(ch["text"], h["start"] - CONTEXT_CHARS, h["start"])
    after = u16slice(ch["text"], h["end"], h["end"] + CONTEXT_CHARS)
    text = run_ai(ai.explain, h["text"], ch["title"], before, after)
    db.set_explanation(hid, text, user["id"])
    return {"explanation": text, "cached": False}


# --------------------------------------------------------------- questions
class GenerateIn(BaseModel):
    document_id: Optional[int] = None
    chapter_id: Optional[int] = None
    highlight_ids: Optional[list[int]] = None
    only_new: bool = True        # skip highlights that already have a question


class AnswerIn(BaseModel):
    answer: str


@app.get("/api/questions", response_model=list[QuestionOut])
def list_questions(document_id: int, chapter_id: Optional[int] = None, user: dict = Depends(auth.get_current_user)):
    _ensure_document_visible(document_id, user["id"])
    return [q_public(r) for r in db.questions_for_document(document_id, user["id"], chapter_id)]


@app.post("/api/questions/generate", response_model=CountOut)
def generate_questions(body: GenerateIn, user: dict = Depends(auth.get_current_user)):
    if body.highlight_ids:
        rows = db.get_highlights(body.highlight_ids, user["id"])
        if not rows:
            raise HTTPException(404, "No such highlights.")
    elif body.chapter_id:
        if not db.get_chapter(body.chapter_id, user["id"]):
            raise HTTPException(404, "Chapter not found.")
        rows = db.highlights_for_chapter(body.chapter_id, user["id"])
    elif body.document_id:
        if not db.get_document(body.document_id, user["id"]):
            raise HTTPException(404, "Document not found.")
        rows = db.highlights_for_document(body.document_id, user["id"])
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


@app.post("/api/questions/{qid}/answer", response_model=AnswerResult)
def answer_question(qid: int, body: AnswerIn, user: dict = Depends(auth.get_current_user)):
    q = db.get_question(qid, user["id"])
    if not q:
        raise HTTPException(404, "Question not found.")
    if not body.answer.strip():
        raise HTTPException(422, "Type an answer first.")
    result = run_ai(ai.grade, q, body.answer)
    db.add_attempt(qid, body.answer.strip(), result["score"], result["feedback"])
    return {**result, "answer": q["answer"], "explanation": q["explanation"], "source_text": q["source_text"]}


# --------------------------------------------------------- study materials
def _model_name(setting):
    """The model recorded with a generated material ("demo" when no API key is set)."""
    return getattr(config, setting) if config.LIVE_AI else "demo"


def _summary_public(r):
    return {
        "id": r["id"], "document_id": r["document_id"], "chapter_id": r["chapter_id"],
        "scope": r["scope"], "title": r["title"], "summary": r["summary"],
        "key_points": r["key_points"], "word_count": r["word_count"], "model": r["model"],
        "created_at": r["created_at"],
    }


def _fc_public(r):
    return {"id": r["id"], "document_id": r["document_id"], "chapter_id": r["chapter_id"],
            "chapter_title": r.get("chapter_title"), "highlight_id": r["highlight_id"],
            "front": r["front"], "back": r["back"], "created_at": r["created_at"]}


def _document_material(doc, user_id, limit=MAX_SUMMARY_CHAPTERS):
    """A document's chapters joined into one text block, plus the total word count."""
    parts, words = [], 0
    for c in doc["chapters"][:limit]:
        full = db.get_chapter(c["id"], user_id)
        if full:
            parts.append(f"## {full['title']}\n\n{full['text']}")
            words += full["word_count"] or 0
    return "\n\n".join(parts), words


class SummaryIn(BaseModel):
    chapter_id: Optional[int] = None      # omit to summarize the whole document
    force: bool = False                   # regenerate even if a summary is already saved


@app.get("/api/documents/{doc_id}/summaries", response_model=list[SummaryOut])
def list_summaries(doc_id: int, scope: Optional[str] = None, user: dict = Depends(auth.get_current_user)):
    _ensure_document_visible(doc_id, user["id"])
    return [_summary_public(r) for r in db.summaries_for_document(doc_id, user["id"], scope)]


@app.post("/api/documents/{doc_id}/summaries", response_model=SummaryOut)
def create_summary(doc_id: int, body: SummaryIn, user: dict = Depends(auth.get_current_user)):
    """Summarize one chapter, or the whole document when no chapter_id is given.

    A saved summary is returned as-is unless force is set, so pressing the button
    twice does not pay for the same AI call again.
    """
    doc = db.get_document(doc_id, user["id"])
    if not doc:
        raise HTTPException(404, "Document not found.")
    if body.chapter_id is not None:
        ch = db.get_chapter(body.chapter_id, user["id"])
        if not ch or ch["document_id"] != doc_id:
            raise HTTPException(404, "Chapter not found.")
        if not body.force:
            if existing := db.latest_summary(doc_id, user["id"], ch["id"]):
                return _summary_public(existing)
        scope, chapter_id, title, text, words = "chapter", ch["id"], ch["title"], ch["text"], ch["word_count"]
    else:
        if not body.force:
            if existing := db.latest_summary(doc_id, user["id"], None):
                return _summary_public(existing)
        scope, chapter_id, title = "document", None, doc["title"]
        text, words = _document_material(doc, user["id"])
        if not text.strip():
            raise HTTPException(422, "This document has no text to summarize.")
    result = run_ai(ai.summarize, title, text)
    sid = db.replace_summary(user["id"], doc_id, chapter_id, scope, title,
                             result["summary"], result["key_points"], words, _model_name("MODEL_SUMMARY"))
    return _summary_public(db.get_summary(sid, user["id"]))


class FlashcardsIn(BaseModel):
    highlight_ids: Optional[list[int]] = None   # default: every highlight in the document
    only_missing: bool = False                  # skip highlights that already have a card


@app.get("/api/documents/{doc_id}/flashcards", response_model=list[FlashcardOut])
def list_flashcards(doc_id: int, user: dict = Depends(auth.get_current_user)):
    _ensure_document_visible(doc_id, user["id"])
    return [_fc_public(r) for r in db.flashcards_for_document(doc_id, user["id"])]


@app.post("/api/documents/{doc_id}/flashcards", response_model=FlashcardBatch)
def create_flashcards(doc_id: int, body: FlashcardsIn, user: dict = Depends(auth.get_current_user)):
    """Write one flashcard per highlight. Regenerating a highlight replaces its card."""
    _ensure_document_visible(doc_id, user["id"])
    if body.highlight_ids:
        rows = [r for r in db.get_highlights(body.highlight_ids, user["id"]) if r["document_id"] == doc_id]
    else:
        rows = db.highlights_for_document(doc_id, user["id"])
    skipped = 0
    if body.only_missing:
        have = db.flashcard_highlight_ids(doc_id, user["id"])
        skipped = sum(1 for r in rows if r["id"] in have)
        rows = [r for r in rows if r["id"] not in have]
    if not rows:
        return {"created": 0, "skipped": skipped, "truncated": False, "warning": None,
                "flashcards": [_fc_public(r) for r in db.flashcards_for_document(doc_id, user["id"])]}

    truncated = len(rows) > MAX_FC_PER_REQUEST
    rows = rows[:MAX_FC_PER_REQUEST]
    chapter_of = {r["id"]: r["chapter_id"] for r in rows}
    items = [{"id": r["id"], "chapter_title": r["chapter_title"], "text": r["text"]} for r in rows]

    created, warning = 0, None
    for i in range(0, len(items), BATCH_SIZE):
        batch = items[i: i + BATCH_SIZE]
        try:
            cards = ai.make_flashcards(batch)
        except (ai.BudgetExceeded, ai.AIError) as e:
            if created == 0:
                raise HTTPException(429 if isinstance(e, ai.BudgetExceeded) else 502, str(e))
            warning = str(e)                           # keep the cards we already made
            break
        ids = [c["highlight_id"] for c in cards]
        db.delete_flashcards_for_highlights(user["id"], ids)
        db.add_flashcards(user["id"], doc_id, [
            {"chapter_id": chapter_of.get(c["highlight_id"]), "highlight_id": c["highlight_id"],
             "front": c["front"], "back": c["back"]} for c in cards
        ])
        created += len(cards)
    return {"created": created, "skipped": skipped, "truncated": truncated, "warning": warning,
            "flashcards": [_fc_public(r) for r in db.flashcards_for_document(doc_id, user["id"])]}


@app.delete("/api/flashcards/{fid}", response_model=OkOut)
def delete_flashcard(fid: int, user: dict = Depends(auth.get_current_user)):
    if not db.delete_flashcard(fid, user["id"]):
        raise HTTPException(404, "Flashcard not found.")
    return {"ok": True}


@app.get("/api/documents/{doc_id}/revision-pack", response_model=RevisionPackOut)
def get_revision_pack(doc_id: int, user: dict = Depends(auth.get_current_user)):
    """The last revision pack built for this document."""
    _ensure_document_visible(doc_id, user["id"])
    row = db.latest_study_material(doc_id, user["id"], "revision_pack")
    if not row:
        raise HTTPException(404, "No revision pack has been generated for this document yet.")
    return {**json.loads(row["content"]), "id": row["id"], "created_at": row["created_at"]}


@app.post("/api/documents/{doc_id}/revision-pack", response_model=RevisionPackOut)
def create_revision_pack(doc_id: int, force: bool = False, user: dict = Depends(auth.get_current_user)):
    """Build a whole revision pack: a summary per chapter, flashcards, and a review list.

    Existing chapter summaries are reused unless force is set, so rebuilding a
    pack after adding a highlight is cheap.
    """
    doc = db.get_document(doc_id, user["id"])
    if not doc:
        raise HTTPException(404, "Document not found.")
    chapters = doc["chapters"]
    if not chapters:
        raise HTTPException(422, "This document has no chapters to build a pack from.")
    model = _model_name("MODEL_SUMMARY")

    summaries = []
    for c in chapters[:MAX_SUMMARY_CHAPTERS]:
        full = db.get_chapter(c["id"], user["id"])
        if not full:
            continue
        row = None if force else db.latest_summary(doc_id, user["id"], full["id"])
        if not row:
            result = run_ai(ai.summarize, full["title"], full["text"])
            sid = db.replace_summary(user["id"], doc_id, full["id"], "chapter", full["title"],
                                     result["summary"], result["key_points"], full["word_count"], model)
            row = db.get_summary(sid, user["id"])
        summaries.append(_summary_public(row))

    highlights = db.highlights_for_document(doc_id, user["id"])[:MAX_FC_PER_REQUEST]
    chapter_of = {r["id"]: r["chapter_id"] for r in highlights}
    items = [{"id": r["id"], "chapter_title": r["chapter_title"], "text": r["text"]} for r in highlights]
    for i in range(0, len(items), BATCH_SIZE):
        cards = run_ai(ai.make_flashcards, items[i: i + BATCH_SIZE])
        ids = [c["highlight_id"] for c in cards]
        db.delete_flashcards_for_highlights(user["id"], ids)
        db.add_flashcards(user["id"], doc_id, [
            {"chapter_id": chapter_of.get(c["highlight_id"]), "highlight_id": c["highlight_id"],
             "front": c["front"], "back": c["back"]} for c in cards
        ])

    review = [
        {"highlight_id": r["id"], "chapter_id": r["chapter_id"], "chapter_title": r["chapter_title"],
         "text": r["text"], "confused": bool(r["confused"]), "has_question": r["question_count"] > 0}
        for r in highlights if r["confused"] or r["question_count"] == 0
    ]
    pack = {
        "document_id": doc_id, "title": doc["title"], "live_ai": config.LIVE_AI, "model": model,
        "summaries": summaries,
        "flashcards": [_fc_public(r) for r in db.flashcards_for_document(doc_id, user["id"])],
        "review": review,
    }
    mid = db.save_study_material(user["id"], doc_id, "revision_pack", json.dumps(pack), model)
    return {**pack, "id": mid}


# ------------------------------------------------------------------- usage
@app.get("/api/usage", response_model=UsageOut)
def usage(user: dict = Depends(auth.get_current_user)):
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
