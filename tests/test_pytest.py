"""pytest suite for StudyLight.  Run from the project folder:  pytest

Complements `test_app.py` (the original script-style checks) with fixture-based
tests of the API surface. Uses a throwaway database and never calls the real
Claude API (no key is set, so the app runs in demo mode).
"""
import io
import itertools
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["STUDY_DB"] = os.path.join(tempfile.mkdtemp(), "pytest.db")
os.environ["UPLOAD_DIR"] = os.path.join(tempfile.mkdtemp(), "uploads")
os.environ.pop("ANTHROPIC_API_KEY", None)

from fastapi.testclient import TestClient  # noqa: E402

import main  # noqa: E402

PASSWORD = "hunter2hunter2"


def _u16(text, sub):
    """Return the (start, end) UTF-16 offsets of `sub` inside `text`."""
    i = text.index(sub)
    return i, i + len(sub)


# ------------------------------------------------------------------- fixtures
@pytest.fixture(scope="module")
def client():
    """A TestClient with the app's lifespan run (so the database is created)."""
    with TestClient(main.app) as c:
        yield c


@pytest.fixture(scope="module")
def account(client):
    """One registered user, with its auth header ready to use."""
    r = client.post("/api/auth/register", json={"email": "pytest@example.com", "password": PASSWORD})
    assert r.status_code == 200, r.text
    token = r.json()["token"]
    return {"id": r.json()["user"]["id"], "token": token, "headers": {"Authorization": f"Bearer {token}"}}


_DOC_SEQ = itertools.count(1)      # module-level so every upload gets unique bytes


@pytest.fixture
def new_doc(client, account):
    """Factory that uploads a fresh text document (unique bytes -> no de-duplication)."""

    def _make(body=None):
        if body is None:
            body = (
                f"Chapter 1: Cells (v{next(_DOC_SEQ)})\n"
                "A cell is the basic unit of life. Energy flows through every ecosystem. "
                "Genes carry the instructions that build an organism.\n\n"
                "Chapter 2: Energy\n"
                "Producers convert sunlight into chemical energy that consumers then use.\n"
            )
        r = client.post(
            "/api/documents",
            files={"file": ("notes.txt", body.encode("utf-8"), "text/plain")},
            headers=account["headers"],
        )
        assert r.status_code == 200, r.text
        return r.json()

    return _make


# --------------------------------------------------------------- health/models
def test_status_reports_models_and_demo_mode(client):
    status = client.get("/api/status").json()
    assert status["live_ai"] is False                      # no API key -> demo mode
    assert {"explain", "questions", "grading", "summary", "flashcards"} <= set(status["models"])
    assert isinstance(status["tokens_today"], int)


def test_openapi_schema_is_served(client):
    assert client.get("/openapi.json").status_code == 200


# ------------------------------------------------------------ errors envelope
def test_missing_token_uses_the_standard_error_shape(client):
    r = client.get("/api/me")
    assert r.status_code == 401
    body = r.json()
    assert isinstance(body["detail"], str)                 # kept as a string for the frontend
    assert body["error"]["code"] == "unauthorized"
    assert body["error"]["message"] == body["detail"]


def test_bad_credentials_use_the_standard_error_shape(client, account):
    r = client.post("/api/auth/login", json={"email": "pytest@example.com", "password": "nope"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"


def test_validation_error_is_readable(client, account):
    r = client.post("/api/highlights", json={}, headers=account["headers"])   # required fields missing
    assert r.status_code == 422
    body = r.json()
    assert body["error"]["code"] == "validation_error"
    assert isinstance(body["detail"], str) and body["detail"].startswith("Invalid request.")
    assert body["errors"]                                        # the raw field errors are kept


# --------------------------------------------------------------- auth + docs
def test_login_returns_a_token(client, account):
    r = client.post("/api/auth/login", json={"email": "pytest@example.com", "password": PASSWORD})
    assert r.status_code == 200
    assert r.json()["user"]["id"] == account["id"]
    assert r.json()["settings"]["auto_complete_sentences"] is False


def test_document_upload_parses_chapters(client, account, new_doc):
    doc = new_doc()
    assert doc["status"] == "ready" and doc["source_format"] == "txt"
    assert [c["title"].split(" (")[0] for c in doc["chapters"]] == ["Chapter 1: Cells", "Chapter 2: Energy"]
    listing = client.get("/api/documents", headers=account["headers"]).json()
    assert any(d["id"] == doc["id"] for d in listing)
    assert client.get(f"/api/documents/{doc['id']}", headers=account["headers"]).json()["title"] == "notes"


def test_chapter_navigation_and_download(client, account, new_doc):
    doc = new_doc()
    first, second = doc["chapters"]
    ch = client.get(f"/api/chapters/{first['id']}", headers=account["headers"]).json()
    assert ch["next_id"] == second["id"] and ch["prev_id"] is None and ch["total"] == 2
    assert "basic unit of life" in ch["text"]
    dl = client.get(f"/api/documents/{doc['id']}/file", headers=account["headers"])
    assert dl.status_code == 200 and dl.content.startswith(b"Chapter 1")


def test_rejects_a_file_whose_content_does_not_match(client, account):
    r = client.post("/api/documents", files={"file": ("fake.pdf", b"just text", "application/pdf")},
                    headers=account["headers"])
    assert r.status_code == 400 and r.json()["error"]["code"] == "bad_request"


# ---------------------------------------------------------------- highlights
def test_highlight_create_patch_delete(client, account, new_doc):
    doc = new_doc()
    ch = doc["chapters"][0]
    text = client.get(f"/api/chapters/{ch['id']}", headers=account["headers"]).json()["text"]
    start, end = _u16(text, "basic unit of life")

    created = client.post("/api/highlights",
                          json={"chapter_id": ch["id"], "start": start, "end": end},
                          headers=account["headers"])
    assert created.status_code == 200
    hl = created.json()
    assert hl["text"] == "basic unit of life" and hl["source"] == "user" and hl["confused"] is False

    assert client.post("/api/highlights", json={"chapter_id": ch["id"], "start": start, "end": end},
                       headers=account["headers"]).status_code == 409          # overlaps -> rejected

    patched = client.patch(f"/api/highlights/{hl['id']}",
                           json={"confused": True, "note": "revise this", "color": "yellow"},
                           headers=account["headers"]).json()
    assert patched["confused"] is True and patched["note"] == "revise this" and patched["updated_at"]

    assert client.delete(f"/api/highlights/{hl['id']}", headers=account["headers"]).json() == {"ok": True}


def test_highlight_filters_and_search(client, account, new_doc):
    doc = new_doc()
    ch = doc["chapters"][0]
    text = client.get(f"/api/chapters/{ch['id']}", headers=account["headers"]).json()["text"]
    for phrase, confused in (("basic unit of life", True), ("Energy flows through every ecosystem", False)):
        s, e = _u16(text, phrase)
        client.post("/api/highlights", json={"chapter_id": ch["id"], "start": s, "end": e, "confused": confused},
                    headers=account["headers"])
    base = f"/api/documents/{doc['id']}/highlights"
    assert len(client.get(base, headers=account["headers"]).json()) == 2
    assert len(client.get(base + "?confused=true", headers=account["headers"]).json()) == 1
    assert len(client.get(base + "?search=Energy", headers=account["headers"]).json()) == 1
    assert client.get(base + "?source=imported", headers=account["headers"]).json() == []


def test_sentence_completion_expands_and_reverts(client, account, new_doc):
    doc = new_doc()
    ch = doc["chapters"][0]
    text = client.get(f"/api/chapters/{ch['id']}", headers=account["headers"]).json()["text"]
    s, e = _u16(text, "basic unit of life")
    # A partial-phrase selection that sits mid-sentence, completed explicitly.
    hl = client.post("/api/highlights",
                     json={"chapter_id": ch["id"], "start": s, "end": e, "complete_sentences": True},
                     headers=account["headers"]).json()
    assert hl["text"] == "A cell is the basic unit of life."       # grew to the whole sentence
    assert hl["original"] and hl["original"]["text"] == "basic unit of life"
    reverted = client.post(f"/api/highlights/{hl['id']}/revert", headers=account["headers"]).json()
    assert reverted["text"] == "basic unit of life" and reverted["original"] is None

    result = client.post(f"/api/documents/{doc['id']}/complete-sentences", headers=account["headers"]).json()
    assert set(result) == {"changed", "merged", "skipped", "total"}


# ----------------------------------------------------------------- questions
def test_questions_generate_answer_and_reveal(client, account, new_doc):
    doc = new_doc()
    ch = doc["chapters"][0]
    text = client.get(f"/api/chapters/{ch['id']}", headers=account["headers"]).json()["text"]
    s, e = _u16(text, "basic unit of life")
    client.post("/api/highlights", json={"chapter_id": ch["id"], "start": s, "end": e},
                headers=account["headers"])

    gen = client.post("/api/questions/generate", json={"document_id": doc["id"]},
                      headers=account["headers"]).json()
    assert gen["created"] >= 1 and gen["failed"] == 0

    qs = client.get(f"/api/questions?document_id={doc['id']}", headers=account["headers"]).json()
    assert qs and all("answer" not in q for q in qs)                 # hidden until attempted
    answered = client.post(f"/api/questions/{qs[0]['id']}/answer", json={"answer": "something"},
                           headers=account["headers"]).json()
    assert answered["verdict"] in {"correct", "partial", "incorrect"}
    assert "answer" in client.get(f"/api/questions?document_id={doc['id']}",
                                  headers=account["headers"]).json()[0]


# ------------------------------------------------------------ study materials
def test_summaries_flashcards_and_revision_pack(client, account, new_doc):
    doc = new_doc()
    ch = doc["chapters"][0]
    text = client.get(f"/api/chapters/{ch['id']}", headers=account["headers"]).json()["text"]
    s, e = _u16(text, "basic unit of life")
    client.post("/api/highlights", json={"chapter_id": ch["id"], "start": s, "end": e, "confused": True},
                headers=account["headers"])

    summary = client.post(f"/api/documents/{doc['id']}/summaries", json={"chapter_id": ch["id"]},
                          headers=account["headers"]).json()
    assert summary["model"] == "demo" and summary["summary"] and isinstance(summary["key_points"], list)

    again = client.post(f"/api/documents/{doc['id']}/summaries", json={"chapter_id": ch["id"]},
                        headers=account["headers"]).json()
    assert again["id"] == summary["id"]                              # cached, not regenerated
    assert client.get(f"/api/documents/{doc['id']}/summaries", headers=account["headers"]).json()

    cards = client.post(f"/api/documents/{doc['id']}/flashcards", json={}, headers=account["headers"]).json()
    assert cards["created"] == 1 and cards["flashcards"][0]["front"] and cards["flashcards"][0]["back"]

    assert client.get(f"/api/documents/{doc['id']}/revision-pack",
                      headers=account["headers"]).status_code == 404      # none until built
    pack = client.post(f"/api/documents/{doc['id']}/revision-pack", headers=account["headers"]).json()
    assert pack["model"] == "demo" and pack["summaries"] and pack["flashcards"]
    assert any(item["confused"] for item in pack["review"])
    assert client.get(f"/api/documents/{doc['id']}/revision-pack", headers=account["headers"]).status_code == 200


# ------------------------------------------------------------- per-user access
def test_a_second_user_cannot_touch_the_first_users_data(client, account, new_doc):
    doc = new_doc()
    r = client.post("/api/auth/register", json={"email": "other@example.com", "password": PASSWORD})
    other = {"Authorization": f"Bearer {r.json()['token']}"}
    assert client.get("/api/documents", headers=other).json() == []
    for path in (f"/api/documents/{doc['id']}", f"/api/chapters/{doc['chapters'][0]['id']}",
                 f"/api/documents/{doc['id']}/highlights", f"/api/documents/{doc['id']}/summaries",
                 f"/api/documents/{doc['id']}/revision-pack"):
        assert client.get(path, headers=other).status_code == 404
    assert client.post(f"/api/documents/{doc['id']}/flashcards", json={}, headers=other).status_code == 404


# ------------------------------------------------------------------ usage
def test_usage_summary_is_available(client, account):
    usage = client.get("/api/usage", headers=account["headers"]).json()
    assert usage["live_ai"] is False
    assert isinstance(usage["by_operation"], list) and isinstance(usage["today"], dict)


# --------------------------------------------------------- PDF page metadata
def test_pdf_chapters_record_pages(client, account):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    for title in ("Alpha", "Beta"):
        c.bookmarkPage(title)
        c.addOutlineEntry(title, title, level=0)
        c.setFont("Helvetica-Bold", 18)
        c.drawString(72, 780, title)
        c.setFont("Helvetica", 11)
        c.drawString(72, 750, "This chapter explains how matter is built from small particles. " * 3)
        c.showPage()
    c.save()

    r = client.post("/api/documents", files={"file": ("book.pdf", buf.getvalue(), "application/pdf")},
                    headers=account["headers"])
    assert r.status_code == 200, r.text
    doc = r.json()
    assert doc["source_format"] == "pdf"
    assert [ch["page_start"] for ch in doc["chapters"]] == [1, 2]
