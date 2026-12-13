# StudyLight

Upload a file, highlight while you study, and get explanations and questions for what you marked.

- Highlights are grouped by chapter.
- Mark a highlight "I don't get this" and it gets an explanation.
- Questions adapt to each highlight: short or simple text gets true/false or fill-in-the-blank, medium text gets multiple choice, long or dense text gets short answer.
- Build a **revision pack**: a summary per chapter (with key points), a flashcard for each highlight, and a "to review" list of the parts you marked confusing.

Supported uploads: **PDF, DOCX, PPTX, DOC, PPT, TXT, MD**. Each account sees only its own documents.

## Run it

Needs Python 3.10+.

```bash
pip install -r requirements.txt
cp .env.example .env        # then paste your key after ANTHROPIC_API_KEY=
python main.py              # open http://127.0.0.1:8000
```

Register an account on first use (email + password). Try `samples/photosynthesis.txt` first. Without an API key the app runs in **demo mode** (simple rules, no AI, no cost) so you can test the whole flow. The header shows which mode you are in. Get a key from console.anthropic.com.

### Tests

No API calls are made by either suite (no key -> demo mode).

```bash
python tests/test_app.py    # script-style end-to-end checks
pytest                      # fixture-based suite (see pytest.ini)
```

### Docker

```bash
docker build -t studylight .
docker run -p 8000:8000 -v studylight-data:/data -e JWT_SECRET=change-me studylight
```

Or with Compose (reads a `.env` file next to it for `JWT_SECRET` / `ANTHROPIC_API_KEY`):

```bash
docker compose up --build
```

The image installs LibreOffice, so legacy `.doc`/`.ppt` uploads work out of the box.

## Formats and how they are read

| Format | Chapters come from | Extra |
|---|---|---|
| PDF | bookmarks, else "Chapter N" headings, else fixed page groups | records `page_start`/`page_end` per chapter |
| DOCX | Word heading styles (or "Chapter N" lines) | tables kept as plain text |
| PPTX | "Section Header" slides, else 10 slides per chapter | records `slide_start`/`slide_end`; speaker notes only if the setting is on |
| TXT / MD | `#` headings or "Chapter N:" lines | |
| DOC / PPT | converted to DOCX/PPTX first, then read as above | needs LibreOffice (see below) |

Every chapter also stores a **paragraph index**: the UTF-16 offset range of each paragraph, plus the page (PDF) or slide (PPTX) it came from. This is what lets a highlight that was already inside the file be mapped back to the exact spot it was marked.

### Legacy .doc and .ppt

These are old OLE2 containers that the modern parsers cannot open, so StudyLight converts them with **LibreOffice headless** (`soffice --headless --convert-to`) in a temporary folder, then reads the result. If LibreOffice is not installed the upload is rejected with a clear message instead of a broken document. Install it (any recent version) and make sure `soffice` is on the `PATH`, or set `SOFFICE_PATH` in `.env` to the binary (for example `C:\Program Files\LibreOffice\program\soffice.exe`). The Docker image already includes it.


## Where AI is used (and where it isn't)

| Job | Uses AI? | Where |
|---|---|---|
| Read PDF / Word / text, find chapters | No | `docparse.py` (bookmarks, heading styles, "Chapter N" lines) |
| Save highlights, group by chapter | No | `db.py`, `main.py` |
| Measure highlight length and difficulty, pick question type | No | `ai.analyze_text`, `ai.plan_question` |
| Explain a passage you didn't understand | **Yes** | `ai.explain` |
| Write the question | **Yes** | `ai.generate_questions` |
| Summarize a chapter or the whole document | **Yes** | `ai.summarize` |
| Write a flashcard for each highlight | **Yes** | `ai.make_flashcards` |
| Detect highlights already marked inside a file | No | `highlight_import.py` |
| Grow a selection to whole sentences | No | `sentence_completion.py` |
| Grade multiple choice, true/false, fill-in-the-blank | No | `ai.grade` (exact and typo-tolerant matching) |
| Grade short answers | **Yes** | `ai.grade` |

### How the adaptive part works

1. Plain code scores each highlight from word count, sentence length, long words and reasoning words ("because", "whereas", ...). Result: easy, medium or hard.
2. If you marked it "I don't get this", the question starts one level easier.
3. Easy gives true/false or fill-in-the-blank, medium gives multiple choice (sometimes fill-in), hard gives short answer.
4. That suggestion goes to Claude with the passage. Claude follows it unless the passage can't support it (for example, no checkable fact for a blank), then it picks the nearest type.

## Tokens

Tokens are the units Claude bills in (roughly 3/4 of a word). Each call costs input tokens (your instructions plus the highlighted text) and output tokens (what Claude writes). Output costs more per token.

- Every call goes through `ai._call`, which records the tokens Claude reports into the `usage` table. Click **Tokens today** in the header to see them by job and model.
- `DAILY_TOKEN_LIMIT` in `.env` stops AI calls once the day's total is reached.
- `MODEL_PRICES` in `.env` makes the usage screen show an estimated cost. Copy the per-million-token prices from the pricing page at docs.claude.com; nothing is hardcoded.

How the app keeps usage low:
- Only highlights are sent, plus about 600 characters of surrounding text for explanations. Never the whole book.
- Questions are written for up to 6 highlights per request, so the instructions are paid for once.
- Explanations are saved; asking again costs nothing unless you press "Explain again".
- Only highlights without a question get new ones, and one click is capped at 30 highlights.
- Small model (`claude-haiku-5-5`) for explaining and writing questions; a stronger one (`claude-sonnet-5-5`) only for grading short answers. Change either in `.env`.

## API errors

Every error uses the same shape, so a client only has to handle one case:

```json
{"detail": "Document not found.",
 "error": {"code": "not_found", "message": "Document not found."}}
```

`detail` is always a readable string. `error.code` is a short machine-readable
code (`not_found`, `unauthorized`, `conflict`, `rate_limited`, `upstream_error`,
`validation_error`, ...). A request whose body/params fail validation returns
`422` with `error.code = "validation_error"`, the same `detail`, and an extra
`errors` list of the individual field errors. Response shapes are described by
Pydantic models in `main.py` and shown in the interactive docs at `/docs`.

## Files

```
main.py        API server (FastAPI): routes, response models, error handling
ai.py          all AI logic: difficulty rules, prompts, Claude calls, grading, token logging
docparse.py    PDF / DOCX / PPTX / TXT / MD -> chapters (+ page/slide metadata)
convert.py     legacy .doc / .ppt -> .docx / .pptx via LibreOffice headless
storage.py     upload validation (magic bytes), filenames, on-disk originals
auth.py        password hashing, signed tokens, get_current_user
db.py          SQLite tables, migrations and queries
config.py      settings from .env
sentence_completion.py   grow a selection to whole sentences (no AI)
highlight_import.py      find highlights already marked inside a file (no AI)
static/index.html   the web app (no build step)
tests/test_app.py   end-to-end checks (run as a script)
tests/test_pytest.py fixture-based pytest suite
pytest.ini     pytest config (keeps test_app.py out of collection)
Dockerfile     image with LibreOffice for legacy conversion
docker-compose.yml   run the image with a persistent data volume
```

## Limits

- Accounts and per-user isolation are in place. Keep the API key on the server only (it already is), and set `JWT_SECRET` in `.env`.
- Scanned PDFs (images of pages) are rejected; OCR is not included.
- Word tables are kept as plain text; images are ignored.
- Chapters come from the file's own structure. A file with none is split by pages or length.
- Highlights can't overlap. Delete one before selecting across it.
- Legacy `.doc`/`.ppt` need LibreOffice; without it those uploads are refused with a clear message.
- Quality of explanations and questions on real study material depends on Claude's output; review the first few before relying on them.
