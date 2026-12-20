
import DocumentCard from "./DocumentCard";

export interface Document {
  id: string;
  name: string;
  format: string;
  size: string;
  uploadedAt: string;
  status: "Processed" | "Processing" | "Failed";
}

interface DocumentListProps {
  documents: Document[];
  onOpen?: (id: string) => void;
  onDelete?: (id: string) => void;
}

export default function DocumentList({
  documents,
  onOpen,
  onDelete,
}: DocumentListProps) {
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold text-[#001969]">
          Your Documents
        </h2>
        <p className="text-sm text-gray-500 mt-1">
          All your uploaded learning materials.
        </p>
      </div>

      {documents.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white py-12 text-center">
          <p className="text-gray-500">
            No documents uploaded yet.
          </p>
          <p className="text-sm text-gray-400 mt-1">
            Upload your first document to get started.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {documents.map((document) => (
            <DocumentCard
              key={document.id}
              document={document}
              onOpen={() => onOpen?.(document.id)}
              onDelete={() => onDelete?.(document.id)}
            />
          ))}
        </div>
      )}
    </section>
  );
}
