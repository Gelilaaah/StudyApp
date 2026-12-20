
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FolderOpen,
  Highlighter,
  BookOpen,
  Brain,
  Layers,
  Settings,
  LogOut,
  PanelLeftClose,
} from "lucide-react";

const workspaceLinks = [
  { name: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { name: "My Documents", href: "/dashboard/documents", icon: FolderOpen },
  { name: "My Highlights", href: "/dashboard/highlights", icon: Highlighter },
  { name: "Chapter Review", href: "/dashboard/chapters", icon: BookOpen },
];

const aiLinks = [
  { name: "AI Study Assistant", href: "/dashboard/ai-assistant", icon: Brain },
  { name: "Flashcards & Quizzes", href: "/dashboard/study-materials", icon: Layers },
];

export default function DashboardSidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex min-h-screen w-64 flex-col border-r border-slate-200 bg-white px-5 py-6">

      {/* Logo */}
      <Link href="/" className="mb-10 flex items-center gap-3 px-2">
        <div className="rounded-xl bg-[#001969] p-2.5 text-white">
          <BookOpen size={23} />
        </div>

        <span className="text-xl font-extrabold tracking-tight text-[#001969]">
          StudyFlow
        </span>
      </Link>

      {/* Workspace */}
      <div className="mb-8">
        <p className="mb-4 px-3 text-xs font-bold uppercase tracking-widest text-slate-400">
          Workspace
        </p>

        <nav className="space-y-1">
          {workspaceLinks.map((link) => {
            const Icon = link.icon;
            const active = pathname === link.href;

            return (
              <Link
                key={link.name}
                href={link.href}
                className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition-all ${
                  active
                    ? "bg-[#E8EEFF] text-[#001969]"
                    : "text-slate-600 hover:bg-slate-50 hover:text-[#001969]"
                }`}
              >
                <Icon size={19} strokeWidth={2} />
                {link.name}
              </Link>
            );
          })}
        </nav>
      </div>

      {/* AI Tools */}
      <div className="mb-8">
        <p className="mb-4 px-3 text-xs font-bold uppercase tracking-widest text-slate-400">
          AI Tools
        </p>

        <nav className="space-y-1">
          {aiLinks.map((link) => {
            const Icon = link.icon;
            const active = pathname === link.href;

            return (
              <Link
                key={link.name}
                href={link.href}
                className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition-all ${
                  active
                    ? "bg-[#E8EEFF] text-[#001969]"
                    : "text-slate-600 hover:bg-slate-50 hover:text-[#001969]"
                }`}
              >
                <Icon size={19} strokeWidth={2} />
                {link.name}
              </Link>
            );
          })}
        </nav>
      </div>

      {/* Bottom Links */}
      <div className="mt-auto space-y-1 border-t border-slate-100 pt-5">
        <Link
          href="/dashboard/settings"
          className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-[#001969]"
        >
          <Settings size={19} />
          Settings
        </Link>

        <Link
          href="/login"
          className="flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold text-slate-600 transition hover:bg-red-50 hover:text-red-600"
        >
          <LogOut size={19} />
          Log Out
        </Link>
      </div>

    </aside>
  );
}
