
import {
  Highlighter,
  Pencil,
  Trash2,
  ExternalLink,
  FileText,
  MapPin,
} from "lucide-react";

import type { Highlight } from "./HighlightList";

interface HighlightCardProps {
  highlight: Highlight;
  onEdit?: () => void;
  onDelete?: () => void;
  onOpen?: () => void;
}

export default function HighlightCard({
  highlight,
  onEdit,
  onDelete,
  onOpen,
}: HighlightCardProps) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 transition hover:border-blue-200">

      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-50">
            <Highlighter size={19} className="text-[#001969]" />
          </div>

          <span className="text-sm font-semibold text-[#001969]">
            Saved Highlight
          </span>
        </div>

        <span className="text-xs text-gray-400">
          {highlight.createdAt}
        </span>
      </div>

      <div className="my-4 rounded-lg border-l-4 border-[#001969] bg-blue-50/70 p-4">
        <p className="text-sm leading-7 text-gray-800">
          {highlight.text}
        </p>
      </div>

      <div className="space-y-2">
        <div className="flex items-center gap-2 text-sm text-gray-600">
          <FileText size={16} className="text-[#001969]" />
          <span>{highlight.documentName}</span>
        </div>

        <div className="flex items-center gap-2 text-sm text-gray-500">
          <MapPin size={16} />
          <span>
            {highlight.chapter} · {highlight.location}
          </span>
        </div>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-gray-100 pt-4">
        <button
          onClick={onOpen}
          className="flex items-center gap-2 text-sm font-medium text-[#001969] hover:text-blue-700"
        >
          <ExternalLink size={16} />
          Open document
        </button>

        <div className="flex items-center gap-2">
          <button
            onClick={onEdit}
            title="Edit highlight"
            className="rounded-lg p-2 text-gray-500 hover:bg-blue-50 hover:text-[#001969]"
          >
            <Pencil size={17} />
          </button>

          <button
            onClick={onDelete}
            title="Delete highlight"
            className="rounded-lg p-2 text-gray-500 hover:bg-red-50 hover:text-red-500"
          >
            <Trash2 size={17} />
          </button>
        </div>
      </div>
    </div>
  );
}
