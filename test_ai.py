import ai
import config

print("LIVE_AI mode:", config.LIVE_AI)

items = [
    {"id": 1, "chapter_title": "Chapter 1",
     "text": "Photosynthesis is the process by which plants convert light energy into chemical energy stored in glucose."},
    {"id": 2, "chapter_title": "Chapter 1",
     "text": "Chlorophyll absorbs mostly red and blue light, which is why leaves look green because green light is reflected."},
    {"id": 3, "chapter_title": "Chapter 2",
     "text": "Cellular respiration releases energy from glucose because mitochondria break it down in the presence of oxygen, which results in ATP, carbon dioxide and water."},
]


def banner(title):
    print("\n" + "=" * 20, title, "=" * 20)


banner("EXPLAIN")
print(ai.explain(items[2]["text"], "Chapter 2"))

banner("SUMMARY")
print(ai.summarize(items))

banner("FLASHCARDS")
for c in ai.generate_flashcards(items):
    print(c)

banner("QUESTIONS")
q_items = []
for it in items:
    a = ai.analyze_text(it["text"])
    q_items.append({**it, "confused": False, "analysis": a,
                    "level": ai.question_level(a), "suggested_type": ai.plan_question(a)})
questions = ai.generate_questions(q_items)
for q in questions:
    print(q)

banner("GRADING (short answer)")
sa = next((q for q in questions if q["type"] == "short_answer"), None)
if sa:
    sa["source_text"] = items[sa["highlight_id"] - 1]["text"]
    print(ai.grade(sa, "Mitochondria break down glucose using oxygen to make ATP."))
else:
    print("No short-answer question this run (normal; try again or change the texts).")