"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { aiService, chapterService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Button, Card, ErrorBox, PageHeader } from "../../../Component/dashboard/ui";
import type { AiRequest, AiResponse } from "@/lib/types";

const actions: { value: AiRequest["action"]; label: string }[] = [
  { value: "summary", label: "Summary" },
  { value: "flashcards", label: "Flashcards" },
  { value: "quiz", label: "Practice quiz" },
  { value: "explain", label: "Explain a concept" },
  { value: "revision", label: "Revision plan" },
];

export default function AiAssistantPage() {
  const chapters = useAsync(() => chapterService.list());
  const [action, setAction] = useState<AiRequest["action"]>("summary");
  const [chapterId, setChapterId] = useState("");
  const [prompt, setPrompt] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AiResponse | null>(null);

  async function generate() {
    setBusy(true);
    setError(null);
    try {
      setResult(
        await aiService.generate({
          action,
          chapterId: chapterId || undefined,
          prompt: prompt || undefined,
        })
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Generation failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="AI Study Assistant" subtitle="Turn your highlights into summaries, quizzes, and revision material." />

      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <Card className="space-y-5">
          <div>
            <label className="mb-2 block text-xs font-bold uppercase tracking-widest text-slate-400">What do you need?</label>
            <div className="flex flex-wrap gap-2">
              {actions.map((a) => (
                <button
                  key={a.value}
                  onClick={() => setAction(a.value)}
                  className={`rounded-full px-3.5 py-1.5 text-sm font-semibold transition ${
                    action === a.value ? "bg-[#001969] text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                  }`}
                >
                  {a.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="mb-2 block text-xs font-bold uppercase tracking-widest text-slate-400">Based on</label>
            <select
              value={chapterId}
              onChange={(e) => setChapterId(e.target.value)}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-[#001969]"
            >
              <option value="">All my highlights</option>
              {chapters.data?.map((c) => (
                <option key={c.id} value={c.id}>{c.documentTitle} — {c.title}</option>
              ))}
            </select>
          </div>

          {action === "explain" && (
            <div>
              <label className="mb-2 block text-xs font-bold uppercase tracking-widest text-slate-400">Concept</label>
              <textarea
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                rows={3}
                placeholder="e.g. Explain how mitochondria produce ATP"
                className="w-full rounded-xl border border-slate-200 p-3 text-sm outline-none focus:border-[#001969]"
              />
            </div>
          )}

          <Button onClick={generate} disabled={busy}>
            <Sparkles size={16} />
            {busy ? "Generating…" : "Generate"}
          </Button>
        </Card>

        <Card className="min-h-[260px]">
          {error && <ErrorBox message={error} />}
          {!result && !error && <p className="text-sm text-slate-400">Your generated study material will appear here.</p>}
          {result && (
            <>
              <p className="mb-3 text-xs font-bold uppercase tracking-widest text-slate-400">{result.action}</p>
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">{result.content}</p>
            </>
          )}
        </Card>
      </div>
    </>
  );
}
