
import { BookOpen } from "lucide-react";

export default function ChaptersHeader() {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <div className="flex items-center gap-2">
          <BookOpen size={24} className="text-[#001969]" />
          <h1 className="text-2xl font-bold text-[#001969]">
            Chapter Review
          </h1>
        </div>

        <p className="mt-1 text-sm text-gray-600">
          Review your saved highlights chapter by chapter.
        </p>
      </div>
    </div>
  );
}
