
import { Highlighter } from "lucide-react";

export default function HighlightsHeader() {
  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-3">
        <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50">
          <Highlighter size={23} className="text-[#001969]" />
        </div>

        <div>
          <h1 className="text-2xl font-bold text-[#001969]">
            My Highlights
          </h1>

          <p className="text-sm text-gray-500">
            Your saved important notes from all your learning materials.
          </p>
        </div>
      </div>
    </div>
  );
}
