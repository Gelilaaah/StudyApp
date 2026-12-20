
"use client";

import { useState } from "react";
import { X, Save } from "lucide-react";

import type { Highlight } from "./HighlightList";

interface EditHighlightProps {
  highlight: Highlight;
  onSave: (updatedText: string) => void;
  onCancel: () => void;
}

export default function EditHighlight({
  highlight,
  onSave,
  onCancel,
}: EditHighlightProps) {
  const [text, setText] = useState(highlight.text);

  const handleSave = () => {
    if (!text.trim()) return;
    onSave(text.trim());
  };

  return (
    <div className="w-full max-w-lg rounded-xl border border-gray-200 bg-white p-6 shadow-sm">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-[#001969]">
            Edit Highlight
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Update your saved highlighted text.
          </p>
        </div>

        <button
          onClick={onCancel}
          className="rounded-lg p-2 text-gray-400 hover:bg-gray-100 hover:text-gray-700"
          aria-label="Close editor"
        >
          <X size={20} />
        </button>
      </div>

      <div className="mb-4">
        <label
          htmlFor="highlight-text"
          className="mb-2 block text-sm font-medium text-gray-700"
        >
          Highlighted Text
        </label>

        <textarea
          id="highlight-text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={6}
          className="w-full resize-none rounded-lg border border-gray-200 p-3 text-sm leading-6 text-gray-800 outline-none transition focus:border-[#001969] focus:ring-2 focus:ring-blue-100"
          placeholder="Enter your highlighted text..."
        />
      </div>

      <div className="flex justify-end gap-3">
        <button
          onClick={onCancel}
          className="rounded-lg border border-gray-200 px-4 py-2.5 text-sm font-medium text-gray-600 hover:bg-gray-50"
        >
          Cancel
        </button>

        <button
          onClick={handleSave}
          disabled={!text.trim()}
          className="flex items-center gap-2 rounded-lg bg-[#001969] px-4 py-2.5 text-sm font-medium text-white hover:bg-[#002B85] disabled:cursor-not-allowed disabled:opacity-50"
        >
          <Save size={16} />
          Save Changes
        </button>
      </div>
    </div>
  );
}
