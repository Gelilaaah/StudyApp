
"use client";

import { useRef, useState } from "react";
import { Upload, FileText, X } from "lucide-react";

interface DocumentUploadProps {
  onUpload?: (files: File[]) => void;
}

export default function DocumentUpload({
  onUpload,
}: DocumentUploadProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);

  const allowedTypes = [
    ".pdf",
    ".ppt",
    ".pptx",
    ".doc",
    ".docx",
  ];

  const handleFiles = (files: FileList | null) => {
    if (!files) return;

    const validFiles = Array.from(files).filter((file) =>
      allowedTypes.some((type) =>
        file.name.toLowerCase().endsWith(type)
      )
    );

    setSelectedFiles((prev) => [...prev, ...validFiles]);
  };

  const removeFile = (index: number) => {
    setSelectedFiles((prev) =>
      prev.filter((_, i) => i !== index)
    );
  };

  const handleUpload = () => {
    if (selectedFiles.length === 0) return;

    onUpload?.(selectedFiles);
    setSelectedFiles([]);
  };

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6">
      <div
        onClick={() => fileInputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handleFiles(e.dataTransfer.files);
        }}
        className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-gray-300 bg-gray-50 px-6 py-10 text-center transition hover:border-[#001969] hover:bg-blue-50/40"
      >
        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-blue-100">
          <Upload size={26} className="text-[#001969]" />
        </div>

        <h3 className="font-semibold text-gray-800">
          Upload your documents
        </h3>

        <p className="mt-2 text-sm text-gray-500">
          Drag and drop files here, or click to browse
        </p>

        <p className="mt-2 text-xs text-gray-400">
          Supported formats: PDF, PPT, PPTX, DOC, DOCX
        </p>

        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.ppt,.pptx,.doc,.docx"
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>

      {selectedFiles.length > 0 && (
        <div className="mt-5 space-y-3">
          {selectedFiles.map((file, index) => (
            <div
              key={`${file.name}-${index}`}
              className="flex items-center justify-between rounded-lg border border-gray-100 p-3"
            >
              <div className="flex items-center gap-3">
                <FileText className="text-[#001969]" size={22} />
                <div>
                  <p className="text-sm font-medium text-gray-800">
                    {file.name}
                  </p>
                  <p className="text-xs text-gray-500">
                    {(file.size / (1024 * 1024)).toFixed(2)} MB
                  </p>
                </div>
              </div>

              <button
                onClick={() => removeFile(index)}
                className="text-gray-400 hover:text-red-500"
                aria-label="Remove file"
              >
                <X size={18} />
              </button>
            </div>
          ))}

          <button
            onClick={handleUpload}
            className="w-full rounded-lg bg-[#001969] py-3 text-sm font-medium text-white hover:bg-[#002B85]"
          >
            Upload {selectedFiles.length}{" "}
            {selectedFiles.length === 1 ? "Document" : "Documents"}
          </button>
        </div>
      )}
    </div>
  );
}
