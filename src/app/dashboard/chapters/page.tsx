"use client";

import { useState } from "react";
import { chapterService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Card, Empty, ErrorBox, Loading, PageHeader } from "../../../Component/dashboard/ui";

export default function ChapterReviewPage() {
  const [selected, setSelected] = useState<string | null>(null);

  const chapters = useAsync(() => chapterService.list());
  const highlights = useAsync(
    async () => (selected ? chapterService.highlights(selected) : []),
    [selected]
  );

  const current = chapters.data?.find((c) => c.id === selected);

  return (
    <>
      <PageHeader title="Chapter Review" subtitle="Pick a chapter to review only its highlights." />

      {chapters.error && <ErrorBox message={chapters.error} onRetry={chapters.refresh} />}
      {chapters.loading && <Loading />}

      <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
        <div className="space-y-2">
          {chapters.data?.map((c) => (
            <button
              key={c.id}
              onClick={() => setSelected(c.id)}
              className={`w-full rounded-xl border p-4 text-left transition ${
                selected === c.id ? "border-[#001969] bg-[#E8EEFF]" : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <p className="text-sm font-semibold text-slate-800">{c.title}</p>
              <p className="mt-0.5 text-xs text-slate-500">{c.documentTitle} · {c.highlightCount} highlights</p>
            </button>
          ))}
        </div>

        <div>
          {!selected && <Empty message="Select a chapter to see its highlights." />}
          {selected && (
            <>
              <h2 className="mb-4 text-lg font-bold text-[#001969]">{current?.title}</h2>
              {highlights.loading && <Loading />}
              {highlights.error && <ErrorBox message={highlights.error} onRetry={highlights.refresh} />}
              {highlights.data?.length === 0 && !highlights.loading && <Empty message="No highlights in this chapter yet." />}
              <div className="space-y-3">
                {highlights.data?.map((h) => (
                  <Card key={h.id}>
                    <p className="rounded-lg px-2 py-1 text-sm leading-relaxed text-slate-800" style={{ backgroundColor: h.color + "66" }}>
                      {h.text}
                    </p>
                    <p className="mt-2 text-xs text-slate-500">Page {h.pageOrSlide}</p>
                  </Card>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    </>
  );
}
