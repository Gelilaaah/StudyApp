
import {
  FileText,
  File,
  FileType,
  Trash2,
  ExternalLink,
} from "lucide-react";

import type { Document } from "./DocumentList";

interface DocumentCardProps {
  document: Document;
  onOpen?: () => void;
  onDelete?: () => void;
}

export default function DocumentCard({
  document,
  onOpen,
  onDelete,
}: DocumentCardProps) {
  const format = document.format.toLowerCase();

  const FileIcon = format === "pdf"
    ? FileText
    : format === "ppt" || format === "pptx"
      ? FileType
      : File;

  const statusStyles = {
    Processed: "bg-blue-50 text-[#001969]",
    Processing: "bg-amber-50 text-amber-700",
    Failed: "bg-red-50 text-red-600",
  };

  return (
    <div className="flex flex-col gap-4 rounded-xl border border-gray-200 bg-white p-4 transition hover:border-blue-200 sm:flex-row sm:items-center sm:justify-between">

      <div className="flex min-w-0 items-center gap-4">
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-blue-50">
          <FileIcon size={24} className="text-[#001969]" />
        </div>

        <div className="min-w-0">
          <h3 className="truncate font-semibold text-gray-800">
            {document.name}
          </h3>

          <p className="mt-1 text-xs text-gray-500">
            {document.format.toUpperCase()} · {document.size} · {document.uploadedAt}
          </p>
        </div>
      </div>

      <div className="flex items-center justify-between gap-4 sm:justify-end">
        <span
          className={`rounded-full px-3 py-1 text-xs font-medium ${statusStyles[document.status]}`}
        >
          {document.status}
        </span>

        <div className="flex items-center gap-2">
          <button
            onClick={onOpen}
            disabled={document.status !== "Processed"}
            title="Open document"
            className="rounded-lg p-2 text-[#001969] transition hover:bg-blue-50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <ExternalLink size={18} />
          </button>

          <button
            onClick={onDelete}
            title="Delete document"
            className="rounded-lg p-2 text-gray-400 transition hover:bg-red-50 hover:text-red-500"
          >
            <Trash2 size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
