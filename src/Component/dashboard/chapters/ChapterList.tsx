
import { BookOpen } from "lucide-react";
import ChapterCard, { Chapter } from "./ChapterCard";

interface ChapterListProps {
  chapters: Chapter[];
  selectedChapterId: string | null;
  onSelect: (id: string) => void;
}

export default function ChapterList({
  chapters,
  selectedChapterId,
  onSelect,
}: ChapterListProps) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-[#001969]">
            Chapters
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            {chapters.length} chapters found
          </p>
        </div>

        <BookOpen size={21} className="text-[#001969]" />
      </div>

      {chapters.length === 0 ? (
        <div className="py-10 text-center">
          <BookOpen size={32} className="mx-auto mb-3 text-gray-400" />

          <p className="font-medium text-gray-700">
            No chapters found
          </p>

          <p className="mt-1 text-sm text-gray-500">
            Chapters will appear here after document processing.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {chapters.map((chapter) => (
            <ChapterCard
              key={chapter.id}
              chapter={chapter}
              isSelected={selectedChapterId === chapter.id}
              onSelect={onSelect}
            />
          ))}
        </div>
      )}
    </div>
  );
}
