"use client";

import { useState } from "react";
import { Check, Pencil, Search, Trash2, X } from "lucide-react";
import { documentService, highlightService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Card, Empty, ErrorBox, Loading, PageHeader } from "../../../Component/dashboard/ui";
import type { Highlight } from "@/lib/types";

export default function HighlightsPage() {
  const [search, setSearch] = useState("");
  const [documentId, setDocumentId] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");

  const docs = useAsync(() => documentService.list());
  const { data, loading, error, refresh } = useAsync(
    () => highlightService.list({ search: search || undefined, documentId: documentId || undefined }),
    [search, documentId]
  );

  async function saveEdit(h: Highlight) {
    await highlightService.update(h.id, { text: draft });
    setEditingId(null);
    refresh();
  }

  async function remove(id: string) {
    if (!confirm("Delete this highlight?")) return;
    await highlightService.remove(id);
    refresh();
  }

  return (
    <>
      <PageHeader title="My Highlights" subtitle="View, edit, and organize everything you've highlighted." />

      <div className="mb-6 flex flex-wrap gap-3">
        <div className="relative min-w-[240px] flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search highlights…"
            className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-9 pr-3 text-sm outline-none focus:border-[#001969]"
          />
        </div>
        <select
          value={documentId}
          onChange={(e) => setDocumentId(e.target.value)}
          className="rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-[#001969]"
        >
          <option value="">All documents</option>
          {docs.data?.map((d) => (
            <option key={d.id} value={d.id}>{d.title}</option>
          ))}
        </select>
      </div>

      {error && <ErrorBox message={error} onRetry={refresh} />}
      {loading && <Loading />}
      {data && data.length === 0 && <Empty message="No highlights match your filters." />}

      <div className="space-y-3">
        {data?.map((h) => (
          <Card key={h.id}>
            <div className="flex gap-4">
              <div className="w-1.5 shrink-0 rounded-full" style={{ backgroundColor: h.color }} />
              <div className="min-w-0 flex-1">
                {editingId === h.id ? (
                  <textarea
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    rows={3}
                    className="w-full rounded-lg border border-slate-300 p-2 text-sm outline-none focus:border-[#001969]"
                  />
                ) : (
                  <p className="text-sm leading-relaxed text-slate-800">{h.text}</p>
                )}
                {h.note && <p className="mt-2 text-xs italic text-slate-500">Note: {h.note}</p>}
                <p className="mt-2 text-xs text-slate-500">
                  {h.documentTitle}
                  {h.chapterTitle && ` · ${h.chapterTitle}`} · p. {h.pageOrSlide} ·{" "}
                  <span className="capitalize">{h.source}</span>
                </p>
              </div>
              <div className="flex shrink-0 items-start gap-1">
                {editingId === h.id ? (
                  <>
                    <button onClick={() => saveEdit(h)} className="rounded-lg p-2 text-green-600 hover:bg-green-50" aria-label="Save"><Check size={17} /></button>
                    <button onClick={() => setEditingId(null)} className="rounded-lg p-2 text-slate-400 hover:bg-slate-50" aria-label="Cancel"><X size={17} /></button>
                  </>
                ) : (
                  <>
                    <button onClick={() => { setEditingId(h.id); setDraft(h.text); }} className="rounded-lg p-2 text-slate-400 hover:bg-slate-50 hover:text-[#001969]" aria-label="Edit"><Pencil size={17} /></button>
                    <button onClick={() => remove(h.id)} className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600" aria-label="Delete"><Trash2 size={17} /></button>
                  </>
                )}
              </div>
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}
