"""SQLite storage: users, documents, chapters, highlights, questions, attempts, token usage."""
import json
import sqlite3
from contextlib import contextmanager

import config

SCHEMA_VERSION = 5

SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS user_settings (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    auto_complete_sentences INTEGER NOT NULL DEFAULT 0,  -- expand highlights to whole sentences
    include_speaker_notes INTEGER NOT NULL DEFAULT 0,     -- PPTX: fold slide notes into the text
    import_underlines INTEGER NOT NULL DEFAULT 0,         -- import underline/squiggly annotations too
    max_pages INTEGER NOT NULL DEFAULT 500,               -- reject files with more pages/slides than this
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    title TEXT NOT NULL,
    filename TEXT NOT NULL,
    file_path TEXT,                       -- where the original upload is kept on disk
    mime_type TEXT,
    file_size INTEGER,
    sha256 TEXT,                          -- content hash, used to de-duplicate uploads
    status TEXT NOT NULL DEFAULT 'ready', -- uploaded | processing | ready | failed
    error_message TEXT,                   -- why a failed document could not be read
    source_format TEXT,                   -- pdf | docx | pptx | doc | ppt | txt | md
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_documents_user ON documents(user_id);
CREATE INDEX IF NOT EXISTS idx_documents_sha ON documents(user_id, sha256);
CREATE TABLE IF NOT EXISTS chapters (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    text TEXT NOT NULL,
    word_count INTEGER NOT NULL DEFAULT 0,
    page_start INTEGER,                  -- first/last PDF page this chapter covers
    page_end INTEGER,
    slide_start INTEGER,                 -- first/last PPTX slide this chapter covers
    slide_end INTEGER
);
CREATE INDEX IF NOT EXISTS idx_chapters_doc ON chapters(document_id, position);
-- Per-paragraph index: UTF-16 offsets into chapters.text plus the page/slide the
-- paragraph came from, so an imported highlight can be mapped back to its origin.
CREATE TABLE IF NOT EXISTS chapter_paragraphs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    start_pos INTEGER NOT NULL,
    end_pos INTEGER NOT NULL,
    page INTEGER,
    slide INTEGER
);
CREATE INDEX IF NOT EXISTS idx_paragraphs_chapter ON chapter_paragraphs(chapter_id, position);
CREATE TABLE IF NOT EXISTS highlights (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chapter_id INTEGER NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id),     -- owner (also reachable via chapter -> document)
    start_pos INTEGER NOT NULL,          -- UTF-16 offsets, same as JavaScript string indexes
    end_pos INTEGER NOT NULL,
    text TEXT NOT NULL,
    confused INTEGER NOT NULL DEFAULT 0, -- 1 = "I didn't understand this"
    explanation TEXT,
    source TEXT NOT NULL DEFAULT 'user', -- user | imported
    original_start INTEGER,              -- the selection before sentence completion
    original_end INTEGER,
    original_text TEXT,
    page_number INTEGER,                 -- page/slide the highlight sits on (imported / PDF)
    slide_number INTEGER,
    note TEXT,                           -- free-text note the reader adds
    color TEXT,                          -- highlight colour ("yellow", "#ffee00", ...)
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_highlights_chapter ON highlights(chapter_id, start_pos);
CREATE INDEX IF NOT EXISTS idx_highlights_user ON highlights(user_id);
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
    operation TEXT NOT NULL,             -- explain | questions | grading | summary | flashcards | revision_pack
    model TEXT NOT NULL,
    input_tokens INTEGER NOT NULL,
    output_tokens INTEGER NOT NULL
);
-- Generated study material. Kept so the study screen can show it again without
-- paying for another AI call; a fresh generation replaces the previous one.
CREATE TABLE IF NOT EXISTS summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chapter_id INTEGER REFERENCES chapters(id) ON DELETE CASCADE,  -- NULL = whole document
    scope TEXT NOT NULL DEFAULT 'chapter',   -- chapter | document
    title TEXT,                              -- what was summarized (chapter or document title)
    summary TEXT NOT NULL,
    key_points TEXT NOT NULL DEFAULT '[]',   -- JSON list of bullet points
    word_count INTEGER,
    model TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_summaries_doc ON summaries(document_id, scope);
CREATE TABLE IF NOT EXISTS flashcards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chapter_id INTEGER REFERENCES chapters(id) ON DELETE CASCADE,
    highlight_id INTEGER REFERENCES highlights(id) ON DELETE CASCADE,  -- passage it came from
    front TEXT NOT NULL,
    back TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_flashcards_doc ON flashcards(document_id);
CREATE TABLE IF NOT EXISTS study_materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES users(id),
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,                      -- revision_pack
    content TEXT NOT NULL,                   -- JSON body of the generated material
    model TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_study_materials_doc ON study_materials(document_id, kind);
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
        _migrate(c)


# --------------------------------------------------------------- migrations
def _columns(c, table):
    return {row["name"] for row in c.execute(f"PRAGMA table_info({table})").fetchall()}


def _ensure_column(c, table, column, ddl):
    """Add a column only if it is missing, so existing databases keep their data."""
    if column not in _columns(c, table):
        c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def _current_version(c):
    row = c.execute("SELECT MAX(version) AS v FROM schema_version").fetchone()
    return (row["v"] if row else 0) or 0


def _migrate(c):
    """Idempotent, backward-compatible migrations guarded by schema_version."""
    version = _current_version(c)
    if version < 1:
        # Phase 1: documents become owned by a user. Existing rows keep user_id NULL.
        _ensure_column(c, "documents", "user_id", "INTEGER REFERENCES users(id)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_documents_user ON documents(user_id)")
    if version < 2:
        # Phase 2: keep the original upload and describe it. Legacy rows were
        # already parsed successfully, so they default to status 'ready'.
        _ensure_column(c, "documents", "file_path", "TEXT")
        _ensure_column(c, "documents", "mime_type", "TEXT")
        _ensure_column(c, "documents", "file_size", "INTEGER")
        _ensure_column(c, "documents", "sha256", "TEXT")
        _ensure_column(c, "documents", "status", "TEXT NOT NULL DEFAULT 'ready'")
        _ensure_column(c, "documents", "error_message", "TEXT")
        _ensure_column(c, "documents", "source_format", "TEXT")
        c.execute("CREATE INDEX IF NOT EXISTS idx_documents_sha ON documents(user_id, sha256)")
    if version < 3:
        # Phase 3: chapters remember the pages/slides they came from, plus a
        # per-paragraph index used to map imported highlights back to an offset.
        _ensure_column(c, "chapters", "page_start", "INTEGER")
        _ensure_column(c, "chapters", "page_end", "INTEGER")
        _ensure_column(c, "chapters", "slide_start", "INTEGER")
        _ensure_column(c, "chapters", "slide_end", "INTEGER")
        c.execute(
            """CREATE TABLE IF NOT EXISTS chapter_paragraphs (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   chapter_id INTEGER NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
                   position INTEGER NOT NULL,
                   start_pos INTEGER NOT NULL,
                   end_pos INTEGER NOT NULL,
                   page INTEGER,
                   slide INTEGER)"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_paragraphs_chapter ON chapter_paragraphs(chapter_id, position)")
    if version < 4:
        # Phase 4: highlight model upgrade. Existing rows keep their data; the
        # new columns describe where a highlight came from and let the reader
        # edit it (note, colour, re-adjust the range).
        _ensure_column(c, "highlights", "user_id", "INTEGER REFERENCES users(id)")
        _ensure_column(c, "highlights", "source", "TEXT NOT NULL DEFAULT 'user'")
        _ensure_column(c, "highlights", "original_start", "INTEGER")
        _ensure_column(c, "highlights", "original_end", "INTEGER")
        _ensure_column(c, "highlights", "original_text", "TEXT")
        _ensure_column(c, "highlights", "page_number", "INTEGER")
        _ensure_column(c, "highlights", "slide_number", "INTEGER")
        _ensure_column(c, "highlights", "note", "TEXT")
        _ensure_column(c, "highlights", "color", "TEXT")
        _ensure_column(c, "highlights", "updated_at", "TEXT")
        c.execute(
            """UPDATE highlights SET user_id = (
                   SELECT d.user_id FROM chapters ch JOIN documents d ON d.id = ch.document_id
                   WHERE ch.id = highlights.chapter_id)
               WHERE user_id IS NULL"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_highlights_user ON highlights(user_id)")
    if version < 5:
        # Phase 7: study materials. Summaries, flashcards and generated revision
        # packs are stored per user so the study screen can show them again
        # without paying for another AI call.
        c.execute(
            """CREATE TABLE IF NOT EXISTS summaries (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   user_id INTEGER REFERENCES users(id),
                   document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                   chapter_id INTEGER REFERENCES chapters(id) ON DELETE CASCADE,
                   scope TEXT NOT NULL DEFAULT 'chapter',
                   title TEXT,
                   summary TEXT NOT NULL,
                   key_points TEXT NOT NULL DEFAULT '[]',
                   word_count INTEGER,
                   model TEXT,
                   created_at TEXT NOT NULL DEFAULT (datetime('now')))"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_summaries_doc ON summaries(document_id, scope)")
        c.execute(
            """CREATE TABLE IF NOT EXISTS flashcards (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   user_id INTEGER REFERENCES users(id),
                   document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                   chapter_id INTEGER REFERENCES chapters(id) ON DELETE CASCADE,
                   highlight_id INTEGER REFERENCES highlights(id) ON DELETE CASCADE,
                   front TEXT NOT NULL,
                   back TEXT NOT NULL,
                   created_at TEXT NOT NULL DEFAULT (datetime('now')))"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_flashcards_doc ON flashcards(document_id)")
        c.execute(
            """CREATE TABLE IF NOT EXISTS study_materials (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   user_id INTEGER REFERENCES users(id),
                   document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                   kind TEXT NOT NULL,
                   content TEXT NOT NULL,
                   model TEXT,
                   created_at TEXT NOT NULL DEFAULT (datetime('now')))"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_study_materials_doc ON study_materials(document_id, kind)")
    if version != SCHEMA_VERSION:
        c.execute("DELETE FROM schema_version")
        c.execute("INSERT INTO schema_version(version) VALUES (?)", (SCHEMA_VERSION,))


def _one(c, sql, args=()):
    row = c.execute(sql, args).fetchone()
    return dict(row) if row else None


def _all(c, sql, args=()):
    return [dict(r) for r in c.execute(sql, args).fetchall()]


# -------------------------------------------------------------------- users
def create_user(email, password_hash):
    """Create a user and its default settings row. Returns the new user id."""
    with connect() as c:
        user_id = c.execute(
            "INSERT INTO users(email, password_hash) VALUES (?, ?)", (email, password_hash)
        ).lastrowid
        c.execute("INSERT INTO user_settings(user_id) VALUES (?)", (user_id,))
    return user_id


def get_user(user_id):
    with connect() as c:
        return _one(c, "SELECT id, email, created_at FROM users WHERE id = ?", (user_id,))


def get_user_by_email(email):
    """Includes password_hash so login can verify it; not for API responses."""
    with connect() as c:
        return _one(c, "SELECT * FROM users WHERE email = ?", (email,))


def get_settings(user_id):
    with connect() as c:
        row = _one(c, "SELECT * FROM user_settings WHERE user_id = ?", (user_id,))
        if not row:
            c.execute("INSERT INTO user_settings(user_id) VALUES (?)", (user_id,))
            row = _one(c, "SELECT * FROM user_settings WHERE user_id = ?", (user_id,))
        return row


_SETTING_COLUMNS = ("auto_complete_sentences", "include_speaker_notes", "import_underlines", "max_pages")


def update_settings(user_id, changes):
    """Update only the known boolean/integer settings; unknown keys are ignored."""
    assignments, args = [], []
    for key, value in changes.items():
        if key in _SETTING_COLUMNS and value is not None:
            assignments.append(f"{key} = ?")
            args.append(int(value))
    with connect() as c:
        if assignments:
            assignments.append("updated_at = datetime('now')")
            c.execute(
                f"UPDATE user_settings SET {', '.join(assignments)} WHERE user_id = ?",
                (*args, user_id),
            )
            row = _one(c, "SELECT * FROM user_settings WHERE user_id = ?", (user_id,))
            if row is None:
                c.execute("INSERT INTO user_settings(user_id) VALUES (?)", (user_id,))
        row = _one(c, "SELECT * FROM user_settings WHERE user_id = ?", (user_id,))
    return row


# ---------------------------------------------------------------- documents
def create_document(user_id, title, filename, file_path, mime_type, file_size, sha256_hex, source_format, status="uploaded"):
    """Insert the document row before parsing; chapters are added later."""
    with connect() as c:
        return c.execute(
            """INSERT INTO documents
                 (user_id, title, filename, file_path, mime_type, file_size, sha256, source_format, status)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (user_id, title, filename, file_path, mime_type, file_size, sha256_hex, source_format, status),
        ).lastrowid


def complete_document(document_id, title, chapters):
    """Mark a document ready: store the parsed title, chapters and paragraph index.

    `chapters` come from docparse and may carry page_start/page_end,
    slide_start/slide_end and a per-paragraph list (text offsets + page/slide).
    """
    with connect() as c:
        c.execute(
            "UPDATE documents SET title = ?, status = 'ready', error_message = NULL WHERE id = ?",
            (title, document_id),
        )
        for i, ch in enumerate(chapters):
            chapter_id = c.execute(
                """INSERT INTO chapters
                     (document_id, position, title, text, word_count,
                      page_start, page_end, slide_start, slide_end)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (document_id, i + 1, ch["title"], ch["text"], ch["word_count"],
                 ch.get("page_start"), ch.get("page_end"),
                 ch.get("slide_start"), ch.get("slide_end")),
            ).lastrowid
            paras = ch.get("paragraphs") or []
            if paras:
                c.executemany(
                    """INSERT INTO chapter_paragraphs
                         (chapter_id, position, start_pos, end_pos, page, slide)
                       VALUES (?,?,?,?,?,?)""",
                    [(chapter_id, j, p["start"], p["end"], p.get("page"), p.get("slide"))
                     for j, p in enumerate(paras)],
                )


def get_chapter_paragraphs(chapter_id):
    """The paragraph index of a chapter: UTF-16 offsets plus page/slide origin."""
    with connect() as c:
        return _all(
            c,
            """SELECT position, start_pos, end_pos, page, slide FROM chapter_paragraphs
               WHERE chapter_id = ? ORDER BY position""",
            (chapter_id,),
        )


def set_document_status(document_id, status, error_message=None):
    with connect() as c:
        c.execute(
            "UPDATE documents SET status = ?, error_message = ? WHERE id = ?",
            (status, (error_message or None) and error_message[:500], document_id),
        )


def find_document_by_sha(user_id, sha256_hex):
    """The user's existing document with this content hash, if any (de-duplication)."""
    with connect() as c:
        return _one(
            c,
            "SELECT id, status FROM documents WHERE user_id = ? AND sha256 = ? ORDER BY id LIMIT 1",
            (user_id, sha256_hex),
        )


def get_document_file(doc_id, user_id):
    with connect() as c:
        return _one(
            c,
            "SELECT filename, file_path, mime_type, source_format FROM documents WHERE id = ? AND user_id = ?",
            (doc_id, user_id),
        )


def list_documents(user_id):
    with connect() as c:
        return _all(
            c,
            """SELECT d.id, d.title, d.filename, d.status, d.source_format, d.created_at,
                      (SELECT COUNT(*) FROM chapters c WHERE c.document_id = d.id) AS chapter_count,
                      (SELECT COUNT(*) FROM highlights h JOIN chapters c ON c.id = h.chapter_id
                        WHERE c.document_id = d.id) AS highlight_count
               FROM documents d WHERE d.user_id = ? ORDER BY d.id DESC""",
            (user_id,),
        )


def get_document(doc_id, user_id):
    with connect() as c:
        doc = _one(
            c,
            """SELECT id, title, filename, status, error_message, source_format, mime_type,
                      file_size, sha256, created_at
               FROM documents WHERE id = ? AND user_id = ?""",
            (doc_id, user_id),
        )
        if not doc:
            return None
        doc["chapters"] = _all(
            c,
            """SELECT c.id, c.position, c.title, c.word_count,
                      c.page_start, c.page_end, c.slide_start, c.slide_end,
                      (SELECT COUNT(*) FROM highlights h WHERE h.chapter_id = c.id) AS highlight_count,
                      (SELECT COUNT(*) FROM highlights h WHERE h.chapter_id = c.id AND h.confused = 1) AS confused_count
               FROM chapters c WHERE c.document_id = ? ORDER BY c.position""",
            (doc_id,),
        )
        return doc


def delete_document(doc_id, user_id):
    with connect() as c:
        return c.execute("DELETE FROM documents WHERE id = ? AND user_id = ?", (doc_id, user_id)).rowcount


def document_exists(doc_id):
    """True if any document has this id, regardless of owner. Used only to tell a
    deleted id apart from another user's id when returning 404."""
    with connect() as c:
        return _one(c, "SELECT id FROM documents WHERE id = ?", (doc_id,)) is not None


def get_chapter(chapter_id, user_id):
    with connect() as c:
        ch = _one(
            c,
            """SELECT ch.* FROM chapters ch JOIN documents d ON d.id = ch.document_id
               WHERE ch.id = ? AND d.user_id = ?""",
            (chapter_id, user_id),
        )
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
       h.explanation, h.source, h.original_start, h.original_end, h.original_text,
       h.page_number, h.slide_number, h.note, h.color,
       h.created_at, h.updated_at, c.title AS chapter_title, c.position AS chapter_position,
       c.document_id AS document_id,
       (SELECT COUNT(*) FROM questions q WHERE q.highlight_id = h.id) AS question_count
FROM highlights h JOIN chapters c ON c.id = h.chapter_id
JOIN documents d ON d.id = c.document_id
"""
_HL_ORDER = " ORDER BY c.position, h.start_pos"
# Restricts any highlight write to the owner, by checking the chapter's document.
_HL_OWNER = (
    "chapter_id IN (SELECT ch.id FROM chapters ch JOIN documents d ON d.id = ch.document_id "
    "WHERE d.user_id = ?)"
)

# Text fields the reader may edit directly on a highlight.
_HL_TEXT_FIELDS = ("note", "color")


def get_highlight(hid, user_id):
    with connect() as c:
        return _one(c, _HL_SELECT + " WHERE h.id = ? AND d.user_id = ?", (hid, user_id))


def get_highlights(ids, user_id):
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    with connect() as c:
        return _all(
            c,
            _HL_SELECT + f" WHERE h.id IN ({marks}) AND d.user_id = ?" + _HL_ORDER,
            (*ids, user_id),
        )


def highlights_for_chapter(chapter_id, user_id):
    with connect() as c:
        return _all(c, _HL_SELECT + " WHERE h.chapter_id = ? AND d.user_id = ?" + _HL_ORDER, (chapter_id, user_id))


def highlights_for_document(doc_id, user_id, chapter_id=None, source=None, confused=None,
                            search=None, sort="position", order="asc"):
    """List a document's highlights with optional filters.

    source: 'user' or 'imported'.  confused: True/False.  search: substring
    matched against the highlight text or its note.  sort: position | created |
    updated; order: asc | desc.
    """
    sql = _HL_SELECT + " WHERE c.document_id = ? AND d.user_id = ?"
    args = [doc_id, user_id]
    if chapter_id is not None:
        sql += " AND h.chapter_id = ?"
        args.append(chapter_id)
    if source in ("user", "imported"):
        sql += " AND h.source = ?"
        args.append(source)
    if confused is not None:
        sql += " AND h.confused = ?"
        args.append(1 if confused else 0)
    if search:
        sql += " AND (h.text LIKE ? OR IFNULL(h.note, '') LIKE ?)"
        like = f"%{search}%"
        args.extend([like, like])
    column = {"created": "h.created_at", "updated": "h.updated_at"}.get(sort, "c.position")
    direction = "DESC" if str(order).lower() == "desc" else "ASC"
    if sort == "position":
        sql += f" ORDER BY c.position {direction}, h.start_pos {direction}"
    else:
        sql += f" ORDER BY {column} {direction}, h.id {direction}"
    with connect() as c:
        return _all(c, sql, tuple(args))


def find_overlaps(chapter_id, start, end, exclude_id=None):
    """Every highlight in the chapter that overlaps [start, end), oldest first."""
    sql = "SELECT * FROM highlights WHERE chapter_id = ? AND start_pos < ? AND end_pos > ?"
    args = [chapter_id, end, start]
    if exclude_id is not None:
        sql += " AND id != ?"
        args.append(exclude_id)
    with connect() as c:
        return _all(c, sql + " ORDER BY created_at, id", tuple(args))


def add_highlight(chapter_id, start, end, text, confused, user_id=None, source="user",
                  original_start=None, original_end=None, original_text=None,
                  page_number=None, slide_number=None, note=None, color=None):
    with connect() as c:
        return c.execute(
            """INSERT INTO highlights
                 (chapter_id, user_id, start_pos, end_pos, text, confused, source,
                  original_start, original_end, original_text, page_number, slide_number,
                  note, color, updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?, datetime('now'))""",
            (chapter_id, user_id, start, end, text, 1 if confused else 0, source,
             original_start, original_end, original_text, page_number, slide_number,
             note, color),
        ).lastrowid


def update_highlight(hid, user_id, changes):
    """Update a highlight's owner-editable fields. Returns the number of rows changed.

    Accepts note, color, confused, (start, end, text) to re-adjust the range, and
    (original_start, original_end, original_text) to set or clear the pre-completion
    selection that revert restores.
    """
    assignments, args = [], []
    for key in _HL_TEXT_FIELDS:
        if key in changes:
            assignments.append(f"{key} = ?")
            args.append(changes[key])
    if "confused" in changes and changes["confused"] is not None:
        assignments.append("confused = ?")
        args.append(1 if changes["confused"] else 0)
    if "start" in changes and "end" in changes and "text" in changes:
        assignments += ["start_pos = ?", "end_pos = ?", "text = ?"]
        args += [changes["start"], changes["end"], changes["text"]]
    if "original_start" in changes:
        assignments += ["original_start = ?", "original_end = ?", "original_text = ?"]
        args += [changes["original_start"], changes["original_end"], changes["original_text"]]
    if not assignments:
        return 0
    assignments.append("updated_at = datetime('now')")
    with connect() as c:
        return c.execute(
            f"UPDATE highlights SET {', '.join(assignments)} WHERE id = ? AND {_HL_OWNER}",
            (*args, hid, user_id),
        ).rowcount


def merge_highlights(keep_id, drop_ids, start, end, text, confused, source,
                     note=None, color=None, page_number=None, slide_number=None,
                     original_start=None, original_end=None, original_text=None):
    """Collapse overlapping highlights into `keep_id` using the union range.

    The caller supplies the union range and its text (cut from the chapter text).
    Notes from the dropped rows are joined so nothing the reader wrote is lost.
    """
    with connect() as c:
        c.execute(
            """UPDATE highlights
               SET start_pos = ?, end_pos = ?, text = ?, confused = ?, source = ?,
                   note = ?, color = ?, page_number = ?, slide_number = ?,
                   original_start = ?, original_end = ?, original_text = ?,
                   updated_at = datetime('now')
               WHERE id = ?""",
            (start, end, text, 1 if confused else 0, source, note, color,
             page_number, slide_number, original_start, original_end, original_text, keep_id),
        )
        if drop_ids:
            marks = ",".join("?" * len(drop_ids))
            c.execute(f"DELETE FROM highlights WHERE id IN ({marks})", tuple(drop_ids))
    return keep_id


def set_explanation(hid, text, user_id):
    """Saving an explanation also marks the highlight as 'didn't understand'."""
    with connect() as c:
        c.execute(
            f"UPDATE highlights SET explanation = ?, confused = 1, updated_at = datetime('now') "
            f"WHERE id = ? AND {_HL_OWNER}",
            (text, hid, user_id),
        )


def delete_highlight(hid, user_id):
    with connect() as c:
        return c.execute(
            f"DELETE FROM highlights WHERE id = ? AND {_HL_OWNER}", (hid, user_id)
        ).rowcount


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
JOIN documents d ON d.id = c.document_id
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


def get_question(qid, user_id):
    with connect() as c:
        return _q(_one(c, _Q_SELECT + " WHERE q.id = ? AND d.user_id = ?", (qid, user_id)))


def questions_for_document(doc_id, user_id, chapter_id=None):
    sql = _Q_SELECT + " WHERE c.document_id = ? AND d.user_id = ?"
    args = [doc_id, user_id]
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


# ---------------------------------------------------------- study materials
def _j(row, field="key_points"):
    """Decode a JSON list column back into a Python list."""
    if row:
        row[field] = json.loads(row.get(field) or "[]")
    return row


def replace_summary(user_id, document_id, chapter_id, scope, title, summary, key_points,
                    word_count=None, model=None):
    """Store a summary, replacing any earlier one for the same scope/target.

    Keeps at most one row per (document, scope, chapter) so regenerating a
    summary does not pile up duplicates.
    """
    with connect() as c:
        if chapter_id is None:
            c.execute(
                "DELETE FROM summaries WHERE document_id = ? AND chapter_id IS NULL AND scope = ? AND user_id = ?",
                (document_id, scope, user_id),
            )
        else:
            c.execute(
                "DELETE FROM summaries WHERE chapter_id = ? AND scope = ? AND user_id = ?",
                (chapter_id, scope, user_id),
            )
        return c.execute(
            """INSERT INTO summaries
                 (user_id, document_id, chapter_id, scope, title, summary, key_points, word_count, model)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (user_id, document_id, chapter_id, scope, title, summary,
             json.dumps(key_points or []), word_count, model),
        ).lastrowid


def get_summary(sid, user_id):
    with connect() as c:
        return _j(_one(c, "SELECT * FROM summaries WHERE id = ? AND user_id = ?", (sid, user_id)))


def latest_summary(document_id, user_id, chapter_id=None):
    """The most recent summary for a chapter (or the whole document when chapter_id is None)."""
    with connect() as c:
        if chapter_id is None:
            return _j(_one(
                c,
                """SELECT * FROM summaries WHERE document_id = ? AND user_id = ?
                   AND chapter_id IS NULL ORDER BY id DESC LIMIT 1""",
                (document_id, user_id),
            ))
        return _j(_one(
            c,
            "SELECT * FROM summaries WHERE chapter_id = ? AND user_id = ? ORDER BY id DESC LIMIT 1",
            (chapter_id, user_id),
        ))


def summaries_for_document(document_id, user_id, scope=None):
    sql = "SELECT * FROM summaries WHERE document_id = ? AND user_id = ?"
    args = [document_id, user_id]
    if scope:
        sql += " AND scope = ?"
        args.append(scope)
    sql += " ORDER BY id DESC"
    with connect() as c:
        return [_j(r) for r in _all(c, sql, tuple(args))]


def delete_flashcards_for_highlights(user_id, highlight_ids):
    """Remove the flashcards generated from these highlights, before regenerating them."""
    if not highlight_ids:
        return 0
    marks = ",".join("?" * len(highlight_ids))
    with connect() as c:
        return c.execute(
            f"DELETE FROM flashcards WHERE user_id = ? AND highlight_id IN ({marks})",
            (user_id, *highlight_ids),
        ).rowcount


def add_flashcards(user_id, document_id, cards):
    """cards: [{chapter_id, highlight_id, front, back}]. Returns the number stored."""
    with connect() as c:
        for card in cards:
            c.execute(
                """INSERT INTO flashcards (user_id, document_id, chapter_id, highlight_id, front, back)
                   VALUES (?,?,?,?,?,?)""",
                (user_id, document_id, card.get("chapter_id"), card.get("highlight_id"),
                 card["front"], card["back"]),
            )
    return len(cards)


def flashcards_for_document(document_id, user_id):
    with connect() as c:
        return _all(
            c,
            """SELECT f.id, f.document_id, f.chapter_id, f.highlight_id, f.front, f.back, f.created_at,
                      c.title AS chapter_title
               FROM flashcards f LEFT JOIN chapters c ON c.id = f.chapter_id
               WHERE f.document_id = ? AND f.user_id = ? ORDER BY f.id""",
            (document_id, user_id),
        )


def flashcard_highlight_ids(document_id, user_id):
    """Set of highlight ids that already have a flashcard, for the only_missing option."""
    with connect() as c:
        return {
            r["highlight_id"]
            for r in _all(
                c,
                "SELECT highlight_id FROM flashcards WHERE document_id = ? AND user_id = ? AND highlight_id IS NOT NULL",
                (document_id, user_id),
            )
        }


def delete_flashcard(fid, user_id):
    with connect() as c:
        return c.execute("DELETE FROM flashcards WHERE id = ? AND user_id = ?", (fid, user_id)).rowcount


def save_study_material(user_id, document_id, kind, content, model=None):
    with connect() as c:
        return c.execute(
            "INSERT INTO study_materials (user_id, document_id, kind, content, model) VALUES (?,?,?,?,?)",
            (user_id, document_id, kind, content, model),
        ).lastrowid


def latest_study_material(document_id, user_id, kind):
    with connect() as c:
        return _one(
            c,
            """SELECT * FROM study_materials WHERE document_id = ? AND user_id = ? AND kind = ?
               ORDER BY id DESC LIMIT 1""",
            (document_id, user_id, kind),
        )
