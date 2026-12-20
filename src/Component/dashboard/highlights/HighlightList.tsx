
import HighlightCard from "./HighlightCard";

export interface Highlight {
  id: string;
  text: string;
  documentName: string;
  chapter: string;
  location: string;
  createdAt: string;
}

interface HighlightListProps {
  highlights: Highlight[];
  onEdit?: (highlight: Highlight) => void;
  onDelete?: (id: string) => void;
  onOpen?: (highlight: Highlight) => void;
}

export default function HighlightList({
  highlights,
  onEdit,
  onDelete,
  onOpen,
}: HighlightListProps) {
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-[#001969]">
          Saved Highlights
        </h2>

        <p className="text-sm text-gray-500 mt-1">
          Important text extracted from your documents.
        </p>
      </div>

      {highlights.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white py-12 text-center">
          <p className="font-medium text-gray-700">
            No highlights yet.
          </p>

          <p className="mt-1 text-sm text-gray-500">
            Highlight important text while reading your documents.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {highlights.map((highlight) => (
            <HighlightCard
              key={highlight.id}
              highlight={highlight}
              onEdit={() => onEdit?.(highlight)}
              onDelete={() => onDelete?.(highlight.id)}
              onOpen={() => onOpen?.(highlight)}
            />
          ))}
        </div>
      )}
    </section>
  );
}
