
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { authService } from "@/lib/api/services";
import { clearSession } from "@/lib/auth";
import {
  LayoutDashboard,
  FolderOpen,
  Highlighter,
  BookOpen,
  Brain,
  Layers,
  Settings,
  LogOut,
  Menu,
  X,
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

function NavGroup({
  label,
  links,
  pathname,
  onNavigate,
}: {
  label: string;
  links: typeof workspaceLinks;
  pathname: string;
  onNavigate: () => void;
}) {
  return (
    <div className="mb-7">
      <p className="mb-3 px-3 text-xs font-bold uppercase tracking-widest text-slate-400">
        {label}
      </p>

      <nav className="space-y-1">
        {links.map((link) => {
          const Icon = link.icon;
          const active = pathname === link.href;

          return (
            <Link
              key={link.name}
              href={link.href}
              onClick={onNavigate}
              className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition-all ${
                active
                  ? "bg-[#E8EEFF] text-[#001969]"
                  : "text-slate-600 hover:bg-slate-50 hover:text-[#001969]"
              }`}
            >
              <Icon size={19} className="shrink-0" />
              {link.name}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

export default function DashboardSidebar() {
  const pathname = usePathname();
  const router = useRouter();

  const [open, setOpen] = useState(false);

  useEffect(() => {
    const closeOnEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };

    document.addEventListener("keydown", closeOnEscape);

    return () => document.removeEventListener("keydown", closeOnEscape);
  }, []);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  async function handleLogout() {
    setOpen(false);

    try {
      await authService.logout();
    } catch {}

    clearSession();
    router.replace("/login");
    router.refresh();
  }

  return (
    <>
      {/* Mobile / Tablet menu hint */}
      <button
        onClick={() => setOpen(true)}
        aria-label="Open dashboard navigation"
        aria-expanded={open}
        className="fixed left-0 top-24 z-40 flex h-12 w-10 items-center justify-center rounded-r-xl border border-l-0 border-slate-200 bg-white text-[#001969] shadow-md transition hover:w-12 hover:bg-[#E8EEFF] lg:hidden"
      >
        <Menu size={21} />
      </button>

      {/* Mobile overlay */}
      {open && (
        <button
          aria-label="Close navigation"
          onClick={() => setOpen(false)}
          className="fixed inset-0 z-40 bg-slate-950/40 backdrop-blur-[2px] lg:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex h-screen w-64 flex-col overflow-y-auto border-r border-slate-200 bg-white px-5 py-6 shadow-xl transition-transform duration-300 ease-in-out lg:sticky lg:top-0 lg:z-20 lg:w-64 lg:shrink-0 lg:translate-x-0 lg:shadow-none ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Logo and close button */}
        <div className="mb-10 flex items-center justify-between">
          <Link
            href="/"
            onClick={() => setOpen(false)}
            className="flex items-center gap-3 px-2"
          >
            <div className="rounded-xl bg-[#001969] p-2.5 text-white">
              <BookOpen size={23} />
            </div>

            <span className="text-xl font-extrabold tracking-tight text-[#001969]">
              StudyFlow
            </span>
          </Link>

          <button
            onClick={() => setOpen(false)}
            aria-label="Close sidebar"
            className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 lg:hidden"
          >
            <X size={20} />
          </button>
        </div>

        {/* Navigation */}
        <div className="flex-1">
          <NavGroup
            label="Workspace"
            links={workspaceLinks}
            pathname={pathname}
            onNavigate={() => setOpen(false)}
          />

          <NavGroup
            label="AI Tools"
            links={aiLinks}
            pathname={pathname}
            onNavigate={() => setOpen(false)}
          />
        </div>

        {/* Bottom actions */}
        <div className="mt-auto border-t border-slate-100 pt-4">
          <Link
            href="/dashboard/settings"
            onClick={() => setOpen(false)}
            className={`mb-1 flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition ${
              pathname === "/dashboard/settings"
                ? "bg-[#E8EEFF] text-[#001969]"
                : "text-slate-600 hover:bg-slate-50 hover:text-[#001969]"
            }`}
          >
            <Settings size={19} />
            Settings
          </Link>

          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold text-slate-600 transition hover:bg-red-50 hover:text-red-600"
          >
            <LogOut size={19} />
            Log Out
          </button>
        </div>
      </aside>
    </>
  );
}
