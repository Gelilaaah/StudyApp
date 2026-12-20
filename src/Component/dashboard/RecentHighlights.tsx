
import {
  Highlighter,
  ArrowRight,
  Bookmark,
} from "lucide-react";

const highlights = [
  {
    title: "Artificial Intelligence",
    chapter: "Chapter 3 · Search Algorithms",
    text: "Search algorithms explore possible states to find a path from the initial state to the goal state.",
    color: "bg-yellow-100",
  },
  {
    title: "Software Engineering",
    chapter: "Chapter 4 · Architecture",
    text: "Software architecture describes the fundamental organization of a software system.",
    color: "bg-blue-100",
  },
  {
    title: "Database Systems",
    chapter: "Chapter 2 · Normalization",
    text: "Normalization minimizes data redundancy and improves database integrity.",
    color: "bg-purple-100",
  },
];

export default function RecentHighlights() {
  return (
    <section className="bg-white border border-gray-200 rounded-2xl p-5">
      <div className="flex items-center justify-between mb-5">
        <div>
          <h2 className="text-lg font-bold text-gray-900">
            Recent Highlights
          </h2>

          <p className="text-sm text-gray-600 mt-1">
            Important concepts you've saved.
          </p>
        </div>

        <Highlighter size={22} className="text-[#001969]" />
      </div>

      <div className="space-y-4">
        {highlights.map((highlight, index) => (
          <div
            key={index}
            className="p-4 rounded-xl border border-gray-100 hover:border-blue-200 transition"
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Bookmark size={16} className="text-[#001969]" />

                <h3 className="text-sm font-semibold text-gray-900">
                  {highlight.title}
                </h3>
              </div>
            </div>

            <p className={`text-sm text-gray-900 leading-relaxed p-3 rounded-lg ${highlight.color}`}>
              "{highlight.text}"
            </p>

            <p className="text-xs text-gray-600 mt-3">
              {highlight.chapter}
            </p>
          </div>
        ))}
      </div>

      <button className="flex items-center gap-2 text-sm font-semibold text-[#001969] mt-5 hover:gap-3 transition-all">
        View all highlights
        <ArrowRight size={16} />
      </button>
    </section>
  );
}
