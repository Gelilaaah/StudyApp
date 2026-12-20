"use client";

import { useEffect, useState } from "react";
import { settingsService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Button, Card, ErrorBox, Loading, PageHeader } from "../../../Component/dashboard/ui";
import type { UserSettings } from "@/lib/types";

const colors = ["#FDE68A", "#BBF7D0", "#BFDBFE", "#FBCFE8"];

function Toggle({ checked, onChange }: { checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      role="switch"
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={`relative h-6 w-11 rounded-full transition ${checked ? "bg-[#001969]" : "bg-slate-300"}`}
    >
      <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white transition-all ${checked ? "left-[22px]" : "left-0.5"}`} />
    </button>
  );
}

export default function SettingsPage() {
  const { data, loading, error, refresh } = useAsync(() => settingsService.get());
  const [form, setForm] = useState<UserSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (data) setForm(data);
  }, [data]);

  async function save() {
    if (!form) return;
    setSaving(true);
    setSaved(false);
    try {
      await settingsService.update(form);
      setSaved(true);
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <PageHeader title="Settings" subtitle="Control how StudyFlow handles your highlights." />

      {error && <ErrorBox message={error} onRetry={refresh} />}
      {loading && <Loading />}

      {form && (
        <Card className="max-w-2xl space-y-6">
          <div className="flex items-start justify-between gap-6">
            <div>
              <p className="font-semibold text-slate-800">Automatic sentence completion</p>
              <p className="mt-1 text-sm text-slate-500">
                When on, partially highlighted sentences are expanded to the full sentence. When off, exactly what you select is saved.
              </p>
            </div>
            <Toggle checked={form.sentenceCompletion} onChange={(v) => setForm({ ...form, sentenceCompletion: v })} />
          </div>

          <div>
            <p className="mb-2 font-semibold text-slate-800">Default highlight color</p>
            <div className="flex gap-3">
              {colors.map((c) => (
                <button
                  key={c}
                  onClick={() => setForm({ ...form, defaultHighlightColor: c })}
                  aria-label={`Color ${c}`}
                  className={`h-9 w-9 rounded-full border-2 ${form.defaultHighlightColor === c ? "border-[#001969]" : "border-transparent"}`}
                  style={{ backgroundColor: c }}
                />
              ))}
            </div>
          </div>

          <div className="flex items-center justify-between gap-6">
            <p className="font-semibold text-slate-800">Email notifications</p>
            <Toggle checked={form.emailNotifications} onChange={(v) => setForm({ ...form, emailNotifications: v })} />
          </div>

          <div className="flex items-center gap-3">
            <Button onClick={save} disabled={saving}>{saving ? "Saving…" : "Save changes"}</Button>
            {saved && <span className="text-sm text-green-600">Saved</span>}
          </div>
        </Card>
      )}
    </>
  );
}
