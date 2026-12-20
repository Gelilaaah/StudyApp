
"use client";

import { useState } from "react";

import DocumentsHeader from "@/Component/dashboard/documents/DocumentsHeader";
import DocumentStats from "@/Component/dashboard/documents/DocumentStats";
import DocumentUpload from "@/Component/dashboard/documents/DocumentUpload";
import DocumentList, {
  Document,
} from "@/Component/dashboard/documents/DocumentList";

const initialDocuments: Document[] = [
  {
    id: "1",
    name: "Software Engineering.pdf",
    format: "PDF",
    size: "4.2 MB",
    uploadedAt: "Dec 18, 2026",
    status: "Processed",
  },
  {
    id: "2",
    name: "Artificial Intelligence.pptx",
    format: "PPTX",
    size: "2.8 MB",
    uploadedAt: "Dec 19, 2026",
    status: "Processing",
  },
  {
    id: "3",
    name: "Database Systems.docx",
    format: "DOCX",
    size: "1.5 MB",
    uploadedAt: "Dec 20, 2026",
    status: "Processed",
  },
];

export default function DocumentsPage() {
  const [documents, setDocuments] =
    useState<Document[]>(initialDocuments);

  const [showUpload, setShowUpload] = useState(false);

  const handleUpload = (files: File[]) => {
    const newDocuments: Document[] = files.map((file) => ({
      id: crypto.randomUUID(),
      name: file.name,
      format: file.name.split(".").pop()?.toUpperCase() || "",
      size: `${(file.size / (1024 * 1024)).toFixed(2)} MB`,
      uploadedAt: new Date().toLocaleDateString(),
      status: "Processing",
    }));

    setDocuments((prev) => [...newDocuments, ...prev]);
    setShowUpload(false);
  };

  const handleDelete = (id: string) => {
    setDocuments((prev) =>
      prev.filter((document) => document.id !== id)
    );
  };

  const handleOpen = (id: string) => {
    console.log("Opening document:", id);
  };

  const processed = documents.filter(
    (doc) => doc.status === "Processed"
  ).length;

  const processing = documents.filter(
    (doc) => doc.status === "Processing"
  ).length;

  return (
    <div className="space-y-8">
      <DocumentsHeader
        onUpload={() => setShowUpload(!showUpload)}
      />

      {showUpload && (
        <DocumentUpload onUpload={handleUpload} />
      )}

      <DocumentStats
        total={documents.length}
        processed={processed}
        processing={processing}
      />

      <DocumentList
        documents={documents}
        onOpen={handleOpen}
        onDelete={handleDelete}
      />
    </div>
  );
}
