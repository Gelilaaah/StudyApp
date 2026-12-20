"use client";

import { useState } from "react";
import ChaptersHeader from "@/Component/dashboard/chapters/ChaptersHeader";
import ChapterList from "@/Component/dashboard/chapters/ChapterList";
import ChapterHighlights, {
  ChapterHighlight,
} from "@/Component/dashboard/chapters/ChapterHighlights";
import { Chapter } from "@/Component/dashboard/chapters/ChapterCard";

export default function ChaptersPage() {
  const [chapters] = useState<Chapter[]>([]);
  const [selectedChapterId, setSelectedChapterId] = useState<string | null>(null);

  const [highlights] = useState<ChapterHighlight[]>([]);

  const selectedChapter = chapters.find(
    (chapter) => chapter.id === selectedChapterId
  );

  return (
    <div className="space-y-6">
      <ChaptersHeader />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-1">
          <ChapterList
            chapters={chapters}
            selectedChapterId={selectedChapterId}
            onSelect={setSelectedChapterId}
          />
        </div>

        <div className="lg:col-span-2">
          <ChapterHighlights
            chapterTitle={selectedChapter?.title ?? "Select a Chapter"}
            highlights={highlights}
          />
        </div>
      </div>
    </div>
  );
}