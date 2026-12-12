"""SQLite storage: documents, chapters, highlights, questions, attempts, token usage."""
import json
import sqlite3
from contextlib import contextmanager

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    word_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_chapters_doc ON chapters(document_id, position);
CREATE TABLE IF NOT EXISTS highlights (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    start_pos INTEGER NOT NULL,          -- UTF-16 offsets, same as JavaScript string indexes
    end_pos INTEGER NOT NULL,
    text TEXT NOT NULL,
    confused INTEGER NOT NULL DEFAULT 0, -- 1 = "I didn't understand this"
    explanation TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_highlights_chapter ON highlights(chapter_id, start_pos);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    highlight_id INTEGER NOT NULL REFERENCES highlights(id) ON DELETE CASCADE,
    type TEXT NOT NULL,                  -- mcq | true_false | fill_blank | short_answer
    difficulty TEXT NOT NULL,            -- easy | medium | hard
    question TEXT NOT NULL,
    options TEXT NOT NULL DEFAULT '[]',  -- JSON list (mcq only)
    answer TEXT NOT NULL,
    accepted TEXT NOT NULL DEFAULT '[]', -- JSON list of extra accepted answers (fill_blank)
    explanation TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_questions_highlight ON questions(highlight_id);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    user_answer TEXT NOT NULL,
    score REAL NOT NULL,                 -- 1 correct, 0.5 partial, 0 incorrect
    feedback TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL DEFAULT (datetime('now')),
    operation TEXT NOT NULL,             -- explain | questions | grading
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL
);
"""


@contextmanager
def connect():
    conn = sqlite3.connect(config.DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as c:
        c.execute("PRAGMA journal_mode = WAL")
        c.executescript(SCHEMA)


def _one(c, sql, args=()):
    row = c.execute(sql, args).fetchone()
    return dict(row) if row else None


def _all(c, sql, args=()):
    return [dict(r) for r in c.execute(sql, args).fetchall()]


# ---------------------------------------------------------------- documents
def add_document(title, filename, chapters):
    with connect() as c:
        doc_id = c.execute(
            "INSERT INTO documents(title, filename) VALUES (?, ?)", (title, filename)
        ).lastrowid
        c.executemany(
            "INSERT INTO chapters(document_id, position, title, text, word_count) VALUES (?,?,?,?,?)",
            [(doc_id, i + 1, ch["title"], ch["text"], ch["word_count"]) for i, ch in enumerate(chapters)],
        )
    return doc_id


def list_documents():
    with connect() as c:
        return _all(
            c,
            """SELECT d.id, d.title, d.filename, d.created_at,
                      (SELECT COUNT(*) FROM chapters c WHERE c.document_id = d.id) AS chapter_count,
                      (SELECT COUNT(*) FROM highlights h JOIN chapters c ON c.id = h.chapter_id
                        WHERE c.document_id = d.id) AS highlight_count
               FROM documents d ORDER BY d.id DESC""",
        )


def get_document(doc_id):
    with connect() as c:
        doc = _one(c, "SELECT id, title, filename, created_at FROM documents WHERE id = ?", (doc_id,))
        if not doc:
            return None
        doc["chapters"] = _all(
            c,
            """SELECT c.id, c.position, c.title, c.word_count,
                      (SELECT COUNT(*) FROM highlights h WHERE h.chapter_id = c.id) AS highlight_count,
                      (SELECT COUNT(*) FROM highlights h WHERE h.chapter_id = c.id AND h.confused = 1) AS confused_count
               FROM chapters c WHERE c.document_id = ? ORDER BY c.position""",
            (doc_id,),
        )
        return doc


def delete_document(doc_id):
    with connect() as c:
        return c.execute("DELETE FROM documents WHERE id = ?", (doc_id,)).rowcount


def get_chapter(chapter_id):
    with connect() as c:
        ch = _one(c, "SELECT * FROM chapters WHERE id = ?", (chapter_id,))
        if not ch:
            return None
        prev = _one(
            c,
            "SELECT id FROM chapters WHERE document_id = ? AND position < ? ORDER BY position DESC LIMIT 1",
            (ch["document_id"], ch["position"]),
        )
        nxt = _one(
            c,
            "SELECT id FROM chapters WHERE document_id = ? AND position > ? ORDER BY position LIMIT 1",
            (ch["document_id"], ch["position"]),
        )
        ch["prev_id"] = prev["id"] if prev else None
        ch["next_id"] = nxt["id"] if nxt else None
        ch["total"] = _one(
            c, "SELECT COUNT(*) AS n FROM chapters WHERE document_id = ?", (ch["document_id"],)
        )["n"]
        return ch


# --------------------------------------------------------------- highlights
_HL_SELECT = """
SELECT h.id, h.chapter_id, h.start_pos AS start, h.end_pos AS "end", h.text, h.confused,
       h.explanation, h.created_at, c.title AS chapter_title, c.position AS chapter_position,
       (SELECT COUNT(*) FROM questions q WHERE q.highlight_id = h.id) AS question_count
FROM highlights h JOIN chapters c ON c.id = h.chapter_id
"""
_HL_ORDER = " ORDER BY c.position, h.start_pos"


def get_highlight(hid):
    with connect() as c:
        return _one(c, _HL_SELECT + " WHERE h.id = ?", (hid,))


def get_highlights(ids):
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    with connect() as c:
        return _all(c, _HL_SELECT + f" WHERE h.id IN ({marks})" + _HL_ORDER, tuple(ids))


def highlights_for_chapter(chapter_id):
    with connect() as c:
        return _all(c, _HL_SELECT + " WHERE h.chapter_id = ?" + _HL_ORDER, (chapter_id,))


def highlights_for_document(doc_id):
    with connect() as c:
        return _all(c, _HL_SELECT + " WHERE c.document_id = ?" + _HL_ORDER, (doc_id,))


def find_overlap(chapter_id, start, end):
    with connect() as c:
        return _one(
            c,
            "SELECT id FROM highlights WHERE chapter_id = ? AND start_pos < ? AND end_pos > ? LIMIT 1",
            (chapter_id, end, start),
        )


def add_highlight(chapter_id, start, end, text, confused):
    with connect() as c:
        return c.execute(
            "INSERT INTO highlights(chapter_id, start_pos, end_pos, text, confused) VALUES (?,?,?,?,?)",
            (chapter_id, start, end, text, 1 if confused else 0),
        ).lastrowid


def set_confused(hid, confused):
    with connect() as c:
        c.execute("UPDATE highlights SET confused = ? WHERE id = ?", (1 if confused else 0, hid))


def set_explanation(hid, text):
    """Saving an explanation also marks the highlight as 'didn't understand'."""
    with connect() as c:
        c.execute("UPDATE highlights SET explanation = ?, confused = 1 WHERE id = ?", (text, hid))


def delete_highlight(hid):
    with connect() as c:
        return c.execute("DELETE FROM highlights WHERE id = ?", (hid,)).rowcount


# ---------------------------------------------------------------- questions
def _q(row):
    if row:
        row["options"] = json.loads(row.get("options") or "[]")
        row["accepted"] = json.loads(row.get("accepted") or "[]")
    return row


_Q_SELECT = """
SELECT q.*, h.text AS source_text, h.chapter_id, c.title AS chapter_title, c.position AS chapter_position,
       a.id AS attempt_id, a.user_answer, a.score, a.feedback
FROM questions q
JOIN highlights h ON h.id = q.highlight_id
JOIN chapters c ON c.id = h.chapter_id
LEFT JOIN attempts a ON a.id = (SELECT MAX(id) FROM attempts WHERE question_id = q.id)
"""


def add_question(highlight_id, q):
    with connect() as c:
        return c.execute(
            """INSERT INTO questions(highlight_id, type, difficulty, question, options, answer, accepted, explanation)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                highlight_id, q["type"], q["difficulty"], q["question"],
                json.dumps(q.get("options") or []), q["answer"],
                json.dumps(q.get("accepted") or []), q.get("explanation") or "",
            ),
        ).lastrowid


def get_question(qid):
    with connect() as c:
        return _q(_one(c, _Q_SELECT + " WHERE q.id = ?", (qid,)))


def questions_for_document(doc_id, chapter_id=None):
    sql = _Q_SELECT + " WHERE c.document_id = ?"
    args = [doc_id]
    if chapter_id:
        sql += " AND c.id = ?"
        args.append(chapter_id)
    sql += " ORDER BY c.position, h.start_pos, q.id"
    with connect() as c:
        return [_q(r) for r in _all(c, sql, tuple(args))]


def add_attempt(question_id, user_answer, score, feedback):
    with connect() as c:
        c.execute(
            "INSERT INTO attempts(question_id, user_answer, score, feedback) VALUES (?,?,?,?)",
            (question_id, user_answer, score, feedback),
        )


# -------------------------------------------------------------------- usage
def log_usage(operation, model, input_tokens, output_tokens):
    with connect() as c:
        c.execute(
            "INSERT INTO usage(operation, model, input_tokens, output_tokens) VALUES (?,?,?,?)",
            (operation, model, int(input_tokens or 0), int(output_tokens or 0)),
        )


def tokens_today():
    with connect() as c:
        return _one(
            c,
            "SELECT COALESCE(SUM(input_tokens + output_tokens), 0) AS n FROM usage WHERE date(ts) = date('now')",
        )["n"]


def usage_summary():
    with connect() as c:
        today = _one(
            c,
            """SELECT COUNT(*) AS calls, COALESCE(SUM(input_tokens),0) AS input_tokens,
                      COALESCE(SUM(output_tokens),0) AS output_tokens
               FROM usage WHERE date(ts) = date('now')""",
        )
        by_op = _all(
            c,
            """SELECT operation, model, COUNT(*) AS calls, SUM(input_tokens) AS input_tokens,
                      SUM(output_tokens) AS output_tokens
               FROM usage GROUP BY operation, model ORDER BY operation, model""",
        )
    return {"today": today, "by_operation": by_op}
