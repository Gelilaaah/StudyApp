
import { Highlighter, FileText, MapPin } from "lucide-react";

export interface ChapterHighlight {
  id: string;
  text: string;
  location: string;
  createdAt: string;
}

interface ChapterHighlightsProps {
  chapterTitle: string;
  highlights: ChapterHighlight[];
}

export default function ChapterHighlights({
  chapterTitle,
  highlights,
}: ChapterHighlightsProps) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold text-[#001969]">
            {chapterTitle}
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            {highlights.length} saved highlights
          </p>
        </div>

        <Highlighter size={21} className="text-[#001969]" />
      </div>

      {highlights.length === 0 ? (
        <div className="py-10 text-center">
          <FileText
            size={32}
            className="mx-auto mb-3 text-gray-400"
          />

          <p className="font-medium text-gray-700">
            No highlights in this chapter yet
          </p>

          <p className="mt-1 text-sm text-gray-500">
            Your saved highlights will appear here.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {highlights.map((highlight) => (
            <div
              key={highlight.id}
              className="rounded-lg border border-gray-200 p-4"
            >
              <p className="leading-7 text-gray-800">
                {highlight.text}
              </p>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-xs text-gray-500">
                <span className="flex items-center gap-1">
                  <MapPin size={14} />
                  {highlight.location}
                </span>

                <span>{highlight.createdAt}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
