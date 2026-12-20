
"use client";

import { useState } from "react";

import HighlightsHeader from "@/Component/dashboard/highlights/HighlightsHeader";
import HighlightList, {
  Highlight,
} from "@/Component/dashboard/highlights/HighlightList";
import EditHighlight from "@/Component/dashboard/highlights/EditHighlight";

const initialHighlights: Highlight[] = [
  {
    id: "1",
    text: "Software engineering is a systematic, disciplined, and measurable approach to the development, operation, and maintenance of software.",
    documentName: "Software Engineering.pdf",
    chapter: "Chapter One",
    location: "Page 12",
    createdAt: "Dec 18, 2026",
  },
  {
    id: "2",
    text: "Artificial Intelligence is the simulation of human intelligence processes by machines, especially computer systems.",
    documentName: "Artificial Intelligence.pptx",
    chapter: "Introduction to AI",
    location: "Slide 8",
    createdAt: "Dec 19, 2026",
  },
  {
    id: "3",
    text: "A database is an organized collection of structured information or data, typically stored electronically.",
    documentName: "Database Systems.docx",
    chapter: "Chapter Two",
    location: "Page 24",
    createdAt: "Dec 20, 2026",
  },
];

export default function HighlightsPage() {
  const [highlights, setHighlights] =
    useState<Highlight[]>(initialHighlights);

  const [editingHighlight, setEditingHighlight] =
    useState<Highlight | null>(null);

  const handleEdit = (highlight: Highlight) => {
    setEditingHighlight(highlight);
  };

  const handleSave = (updatedText: string) => {
    if (!editingHighlight) return;

    setHighlights((prev) =>
      prev.map((highlight) =>
        highlight.id === editingHighlight.id
          ? { ...highlight, text: updatedText }
          : highlight
      )
    );

    setEditingHighlight(null);
  };

  const handleDelete = (id: string) => {
    setHighlights((prev) =>
      prev.filter((highlight) => highlight.id !== id)
    );
  };

  const handleOpen = (highlight: Highlight) => {
    console.log("Open original document:", highlight.documentName);
  };

  return (
    <div className="space-y-8">
      <HighlightsHeader />

      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-[#001969]">
            {highlights.length} Saved Highlights
          </h2>
          <p className="text-sm text-gray-500">
            Your important extracted information.
          </p>
        </div>
      </div>

      <HighlightList
        highlights={highlights}
        onEdit={handleEdit}
        onDelete={handleDelete}
        onOpen={handleOpen}
      />

      {editingHighlight && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
          <EditHighlight
            highlight={editingHighlight}
            onSave={handleSave}
            onCancel={() => setEditingHighlight(null)}
          />
        </div>
      )}
    </div>
  );
}
