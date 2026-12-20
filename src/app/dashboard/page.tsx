"use client";

import Link from "next/link";
import { FolderOpen, Highlighter, BookOpen, Layers } from "lucide-react";
import { dashboardService, documentService, highlightService } from "@/lib/api/services";
import { useAsync } from "@/hooks/useAsync";
import { Card, ErrorBox, Loading, PageHeader } from "../../Component/dashboard/ui";

export default function DashboardHome() {
  const stats = useAsync(() => dashboardService.getStats());
  const docs = useAsync(() => documentService.list());
  const highlights = useAsync(() => highlightService.list());

  const tiles = [
    { label: "Documents", value: stats.data?.documents, icon: FolderOpen, href: "/dashboard/documents" },
    { label: "Highlights", value: stats.data?.highlights, icon: Highlighter, href: "/dashboard/highlights" },
    { label: "Chapters", value: stats.data?.chapters, icon: BookOpen, href: "/dashboard/chapters" },
    { label: "Study Materials", value: stats.data?.studyMaterials, icon: Layers, href: "/dashboard/study-materials" },
  ];

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Your study progress at a glance." />

      {stats.error && <ErrorBox message={stats.error} onRetry={stats.refresh} />}

      <div className="mb-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {tiles.map(({ label, value, icon: Icon, href }) => (
          <Link key={label} href={href}>
            <Card className="transition hover:border-[#001969]/30">
              <div className="mb-3 inline-flex rounded-xl bg-[#E8EEFF] p-2.5 text-[#001969]">
                <Icon size={20} />
              </div>
              <p className="text-3xl font-extrabold text-[#001969]">{stats.loading ? "–" : value}</p>
              <p className="text-sm text-slate-500">{label}</p>
            </Card>
          </Link>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-bold text-slate-800">Recent documents</h2>
            <Link href="/dashboard/documents" className="text-sm font-semibold text-[#001969]">View all</Link>
          </div>
          {docs.loading ? (
            <Loading />
          ) : (
            <ul className="divide-y divide-slate-100">
              {docs.data?.slice(0, 4).map((d) => (
                <li key={d.id} className="flex items-center justify-between py-3 text-sm">
                  <span className="font-medium text-slate-700">{d.title}</span>
                  <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs uppercase text-slate-500">{d.format}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-bold text-slate-800">Latest highlights</h2>
            <Link href="/dashboard/highlights" className="text-sm font-semibold text-[#001969]">View all</Link>
          </div>
          {highlights.loading ? (
            <Loading />
          ) : (
            <ul className="space-y-3">
              {highlights.data?.slice(0, 3).map((h) => (
                <li key={h.id} className="rounded-xl p-3 text-sm text-slate-700" style={{ backgroundColor: h.color + "55" }}>
                  {h.text}
                  <p className="mt-1 text-xs text-slate-500">{h.documentTitle}</p>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </>
  );
}
