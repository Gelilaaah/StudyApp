# StudyLight

Upload a file, highlight while you study, and get explanations and questions for what you marked.

- Highlights are grouped by chapter.
- Mark a highlight "I don't get this" and it gets an explanation.
- Questions adapt to each highlight: short or simple text gets true/false or fill-in-the-blank, medium text gets multiple choice, long or dense text gets short answer.

## Run it

Needs Python 3.10+.

```bash
pip install -r requirements.txt
cp .env.example .env        # then paste your key after ANTHROPIC_API_KEY=
python main.py              # open http://127.0.0.1:8000
```

Try `samples/photosynthesis.txt` first. Without an API key the app runs in **demo mode** (simple rules, no AI, no cost) so you can test the whole flow. The header shows which mode you are in. Get a key from console.anthropic.com.

Run the checks with `python tests/test_app.py` (no API calls are made).

## Where AI is used (and where it isn't)

| Job | Uses AI? | Where |
|---|---|---|
| Read PDF / Word / text, find chapters | No | `docparse.py` (bookmarks, heading styles, "Chapter N" lines) |
| Save highlights, group by chapter | No | `db.py`, `main.py` |
| Measure highlight length and difficulty, pick question type | No | `ai.analyze_text`, `ai.plan_question` |
| Explain a passage you didn't understand | **Yes** | `ai.explain` |
| Write the question | **Yes** | `ai.generate_questions` |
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

## Files

```
main.py        API server (FastAPI)
ai.py          all AI logic: difficulty rules, prompts, Claude calls, grading, token logging
docparse.py    PDF / DOCX / TXT / MD -> chapters
db.py          SQLite tables and queries
config.py      settings from .env
static/index.html   the web app (no build step)
tests/test_app.py   end-to-end checks
```

## Limits

- Single user, no login. Before putting it online, add accounts, and keep the API key on the server only (it already is).
- Scanned PDFs (images of pages) are rejected; OCR is not included.
- Word tables are kept as plain text; images are ignored.
- Chapters come from the file's own structure. A file with none is split by pages or length.
- Highlights can't overlap. Delete one before selecting across it.
- Quality of explanations and questions on real study material depends on Claude's output; review the first few before relying on them.
