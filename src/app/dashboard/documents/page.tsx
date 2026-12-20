"use client";

import { useRef, useState } from "react";
import { FileText, Trash2, Upload } from "lucide-react";
import { documentService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Button, Card, Empty, ErrorBox, Loading, PageHeader } from "../../../Component/dashboard/ui";

const ACCEPTED = ".pdf,.ppt,.pptx,.doc,.docx";
const MAX_MB = 50; // keep in sync with backend validation

const statusStyle: Record<string, string> = {
  ready: "bg-green-50 text-green-700",
  processing: "bg-amber-50 text-amber-700",
  uploaded: "bg-slate-100 text-slate-600",
  failed: "bg-red-50 text-red-700",
};

const formatSize = (b: number) => `${(b / 1_000_000).toFixed(1)} MB`;

export default function DocumentsPage() {
  const { data, loading, error, refresh } = useAsync(() => documentService.list());
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFile(file?: File) {
    if (!file) return;
    setUploadError(null);

    const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
    if (!ACCEPTED.includes(`.${ext}`)) {
      setUploadError("Unsupported format. Please upload a PDF, PowerPoint, or Word file.");
      return;
    }
    if (file.size > MAX_MB * 1_000_000) {
      setUploadError(`File is too large. Maximum size is ${MAX_MB} MB.`);
      return;
    }

    setUploading(true);
    try {
      await documentService.upload(file);
      await refresh();
    } catch (e) {
      setUploadError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  }

  async function handleDelete(id: string) {
    if (!confirm("Delete this document and all of its highlights?")) return;
    await documentService.remove(id);
    refresh();
  }

  return (
    <>
      <PageHeader
        title="My Documents"
        subtitle="Upload PDF, PowerPoint, or Word files to start highlighting."
        action={
          <>
            <input ref={inputRef} type="file" accept={ACCEPTED} hidden onChange={(e) => handleFile(e.target.files?.[0])} />
            <Button onClick={() => inputRef.current?.click()} disabled={uploading}>
              <Upload size={16} />
              {uploading ? "Uploading…" : "Upload document"}
            </Button>
          </>
        }
      />

      {uploadError && <div className="mb-4"><ErrorBox message={uploadError} /></div>}
      {error && <ErrorBox message={error} onRetry={refresh} />}
      {loading && <Loading />}
      {data && data.length === 0 && <Empty message="No documents yet. Upload your first file to get started." />}

      <div className="space-y-3">
        {data?.map((d) => (
          <Card key={d.id} className="flex items-center gap-4">
            <div className="rounded-xl bg-[#E8EEFF] p-3 text-[#001969]">
              <FileText size={22} />
            </div>
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold text-slate-800">{d.title}</p>
              <p className="text-xs text-slate-500">
                {d.format.toUpperCase()} · {formatSize(d.sizeBytes)} · {d.highlightCount} highlights · {d.chapterCount} chapters
              </p>
            </div>
            <span className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${statusStyle[d.status]}`}>{d.status}</span>
            <button onClick={() => handleDelete(d.id)} className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600" aria-label="Delete document">
              <Trash2 size={18} />
            </button>
          </Card>
        ))}
      </div>
    </>
  );
}
