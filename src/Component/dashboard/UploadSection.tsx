
"use client";

import { useRef, useState } from "react";
import { UploadCloud, FileText, X } from "lucide-react";

export default function UploadSection() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);

  const handleFile = (selectedFile?: File) => {
    if (!selectedFile) return;

    const allowedTypes = [
      "pdf",
      "ppt",
      "pptx",
      "doc",
      "docx",
    ];

    const extension = selectedFile.name.split(".").pop()?.toLowerCase();

    if (!extension || !allowedTypes.includes(extension)) {
      alert("Please upload a PDF, PPT, PPTX, DOC or DOCX file.");
      return;
    }

    setFile(selectedFile);
  };

  return (
    <section
      id="upload"
      className="bg-white border border-gray-200 rounded-2xl p-6"
    >
      <div className="mb-5">
        <h2 className="text-lg font-bold text-gray-900">
          Upload Your Documents
        </h2>

        <p className="text-sm text-gray-600 mt-1">
          Turn your learning materials into smart study resources.
        </p>
      </div>

      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handleFile(e.dataTransfer.files[0]);
        }}
        className="border-2 border-dashed border-blue-200 bg-blue-50/50 rounded-xl p-8 text-center cursor-pointer hover:border-[#001969] hover:bg-blue-50 transition"
      >
        <div className="w-14 h-14 bg-white rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-sm">
          <UploadCloud size={28} className="text-[#001969]" />
        </div>

        <h3 className="font-semibold text-gray-900">
          Drag and drop your file here
        </h3>

        <p className="text-sm text-gray-600 mt-2">
          or click to browse your computer
        </p>

        <p className="text-xs text-gray-500 mt-4">
          PDF, PPT, PPTX, DOC, DOCX
        </p>

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.ppt,.pptx,.doc,.docx"
          hidden
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </div>

      {file && (
        <div className="flex items-center justify-between mt-4 p-3 border border-gray-200 rounded-xl">
          <div className="flex items-center gap-3 min-w-0">
            <FileText className="text-[#001969] shrink-0" />
            <span className="text-sm font-medium text-gray-800 truncate">
              {file.name}
            </span>
          </div>

          <button
            onClick={() => setFile(null)}
            className="text-gray-500 hover:text-red-500"
            aria-label="Remove file"
          >
            <X size={19} />
          </button>
        </div>
      )}
    </section>
  );
}
