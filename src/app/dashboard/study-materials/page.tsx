"use client";

import { useState } from "react";
import { FileText, Layers, ListChecks } from "lucide-react";
import { studyMaterialService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Card, Empty, ErrorBox, Loading, PageHeader } from "../../../Component/dashboard/ui";
import type { Flashcard, QuizQuestion, StudyMaterial } from "@/lib/types";

const icons = { flashcards: Layers, quiz: ListChecks, summary: FileText };

function FlashcardViewer({ cards }: { cards: Flashcard[] }) {
  const [i, setI] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const card = cards[i];
  if (!card) return <Empty message="No flashcards." />;

  return (
    <div>
      <button
        onClick={() => setFlipped(!flipped)}
        className="flex min-h-[180px] w-full items-center justify-center rounded-2xl border border-slate-200 bg-white p-8 text-center text-lg font-semibold text-[#001969]"
      >
        {flipped ? card.answer : card.question}
      </button>
      <div className="mt-4 flex items-center justify-between text-sm">
        <button disabled={i === 0} onClick={() => { setI(i - 1); setFlipped(false); }} className="font-semibold text-[#001969] disabled:opacity-30">Previous</button>
        <span className="text-slate-500">{i + 1} / {cards.length} · click card to flip</span>
        <button disabled={i === cards.length - 1} onClick={() => { setI(i + 1); setFlipped(false); }} className="font-semibold text-[#001969] disabled:opacity-30">Next</button>
      </div>
    </div>
  );
}

function QuizViewer({ questions }: { questions: QuizQuestion[] }) {
  const [answers, setAnswers] = useState<Record<string, number>>({});

  return (
    <div className="space-y-4">
      {questions.map((q) => {
        const picked = answers[q.id];
        const answered = picked !== undefined;
        return (
          <Card key={q.id}>
            <p className="mb-3 font-semibold text-slate-800">{q.question}</p>
            <div className="space-y-2">
              {q.options.map((opt, idx) => {
                const correct = idx === q.correctIndex;
                const style = !answered
                  ? "border-slate-200 hover:border-[#001969]"
                  : correct
                  ? "border-green-400 bg-green-50"
                  : idx === picked
                  ? "border-red-300 bg-red-50"
                  : "border-slate-200 opacity-60";
                return (
                  <button
                    key={idx}
                    disabled={answered}
                    onClick={() => setAnswers({ ...answers, [q.id]: idx })}
                    className={`w-full rounded-xl border px-4 py-2.5 text-left text-sm transition ${style}`}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
            {answered && <p className="mt-3 text-sm text-slate-500">{q.explanation}</p>}
          </Card>
        );
      })}
    </div>
  );
}

export default function StudyMaterialsPage() {
  const materials = useAsync(() => studyMaterialService.list());
  const [active, setActive] = useState<StudyMaterial | null>(null);

  const content = useAsync<
    { cards: Flashcard[] } | { questions: QuizQuestion[] } | null
  >(async () => {
    if (!active) return null;
    if (active.type === "flashcards") return { cards: await studyMaterialService.flashcards(active.id) };
    if (active.type === "quiz") return { questions: await studyMaterialService.quiz(active.id) };
    return null;
  }, [active?.id]);

  return (
    <>
      <PageHeader title="Flashcards & Quizzes" subtitle="Study material generated from your highlights." />

      {materials.error && <ErrorBox message={materials.error} onRetry={materials.refresh} />}
      {materials.loading && <Loading />}
      {materials.data?.length === 0 && <Empty message="Nothing generated yet. Try the AI Study Assistant." />}

      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <div className="space-y-2">
          {materials.data?.map((m) => {
            const Icon = icons[m.type];
            return (
              <button
                key={m.id}
                onClick={() => setActive(m)}
                className={`flex w-full items-start gap-3 rounded-xl border p-4 text-left transition ${
                  active?.id === m.id ? "border-[#001969] bg-[#E8EEFF]" : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <Icon size={18} className="mt-0.5 text-[#001969]" />
                <div>
                  <p className="text-sm font-semibold text-slate-800">{m.title}</p>
                  <p className="text-xs text-slate-500">{m.sourceLabel} · {m.itemCount} items</p>
                </div>
              </button>
            );
          })}
        </div>

        <div>
          {!active && <Empty message="Select a set to start studying." />}
          {active && content.loading && <Loading />}
          {active && content.data && "cards" in content.data && <FlashcardViewer cards={content.data.cards} />}
          {active && content.data && "questions" in content.data && <QuizViewer questions={content.data.questions} />}
          {active?.type === "summary" && <Card><p className="text-sm text-slate-600">Summary viewer will load from the backend once connected.</p></Card>}
        </div>
      </div>
    </>
  );
}
