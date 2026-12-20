
import { BookOpen, Highlighter, ChevronRight } from "lucide-react";

export interface Chapter {
  id: string;
  title: string;
  chapterNumber: number;
  startPage: number;
  endPage: number;
  highlightsCount: number;
}

interface ChapterCardProps {
  chapter: Chapter;
  isSelected: boolean;
  onSelect: (id: string) => void;
}

export default function ChapterCard({
  chapter,
  isSelected,
  onSelect,
}: ChapterCardProps) {
  return (
    <button
      onClick={() => onSelect(chapter.id)}
      className={`w-full rounded-xl border p-4 text-left transition-all ${
        isSelected
          ? "border-[#001969] bg-blue-50 shadow-sm"
          : "border-gray-200 bg-white hover:border-blue-200 hover:bg-gray-50"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div
            className={`rounded-lg p-2 ${
              isSelected
                ? "bg-[#001969] text-white"
                : "bg-gray-100 text-gray-600"
            }`}
          >
            <BookOpen size={19} />
          </div>

          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-gray-500">
              Chapter {chapter.chapterNumber}
            </p>

            <h3 className="mt-1 font-semibold text-gray-900">
              {chapter.title}
            </h3>
          </div>
        </div>

        <ChevronRight
          size={18}
          className={isSelected ? "text-[#001969]" : "text-gray-400"}
        />
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-4 text-xs text-gray-500">
        <span>
          Pages {chapter.startPage}–{chapter.endPage}
        </span>

        <span className="flex items-center gap-1">
          <Highlighter size={14} />
          {chapter.highlightsCount} highlights
        </span>
      </div>
    </button>
  );
}
