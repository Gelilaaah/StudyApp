
import { Upload } from "lucide-react";

interface DocumentsHeaderProps {
  onUpload?: () => void;
}

export default function DocumentsHeader({
  onUpload,
}: DocumentsHeaderProps) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
      <div>
        <h1 className="text-2xl font-bold text-[#001969]">
          My Documents
        </h1>

        <p className="text-sm text-gray-500 mt-1">
          Manage and access all your learning materials in one place.
        </p>
      </div>

      <button
        onClick={onUpload}
        className="inline-flex items-center justify-center gap-2
        rounded-lg bg-[#001969] px-5 py-2.5 text-sm font-medium
        text-white transition hover:bg-[#002B85]"
      >
        <Upload size={18} />
        Upload Document
      </button>
    </div>
  );
}
