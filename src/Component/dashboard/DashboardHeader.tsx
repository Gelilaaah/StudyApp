
"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowLeft,
  Bell,
  ChevronDown,
  LogOut,
  Settings,
  Upload,
  User,
} from "lucide-react";
import { authService, userService } from "@/lib/api/services";
import { clearSession } from "@/lib/auth";
import { useAsync } from "@/hooks/useAsync";

const titles: Record<string, string> = {
  "/dashboard": "Dashboard",
  "/dashboard/documents": "My Documents",
  "/dashboard/highlights": "My Highlights",
  "/dashboard/chapters": "Chapter Review",
  "/dashboard/ai-assistant": "AI Study Assistant",
  "/dashboard/study-materials": "Flashcards & Quizzes",
  "/dashboard/settings": "Settings",
};

export default function DashboardHeader() {
  const pathname = usePathname();
  const router = useRouter();
  const { data: user } = useAsync(() => userService.me());

  const [open, setOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node))
        setOpen(false);
    };

    const onKey = (e: KeyboardEvent) =>
      e.key === "Escape" && setOpen(false);

    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);

    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, []);

  async function handleLogout() {
    setOpen(false);
    try {
      await authService.logout();
    } catch {}
    clearSession();
    router.replace("/login");
    router.refresh();
  }

  const initials =
    user?.name
      .split(" ")
      .map((p) => p[0])
      .join("")
      .slice(0, 2)
      .toUpperCase() ?? "";

  return (
    <header className="sticky top-0 z-20 flex h-16 w-full items-center justify-between gap-2 border-b border-slate-200 bg-white px-3 sm:px-5 md:px-6 lg:px-8">
      {/* Left */}
      <div className="flex min-w-0 items-center gap-2 sm:gap-4">
        <Link
          href="/"
          className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-slate-200 px-2.5 py-2 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-[#001969] sm:px-3.5"
        >
          <ArrowLeft size={16} />
          <span className="hidden sm:inline">Back to Home</span>
        </Link>

        <h2 className="hidden truncate text-sm font-bold text-slate-500 md:block">
          {titles[pathname] ?? "StudyFlow"}
        </h2>
      </div>

      {/* Right */}
      <div className="flex shrink-0 items-center gap-1 sm:gap-3">
        <Link
          href="/dashboard/documents"
          className="inline-flex items-center gap-2 rounded-xl bg-[#001969] px-3 py-2 text-sm font-semibold text-white transition hover:bg-[#00124a] sm:px-4"
        >
          <Upload size={16} />
          <span className="hidden sm:inline">Upload</span>
        </Link>

        <button
          className="relative rounded-xl p-2.5 text-slate-500 transition hover:bg-slate-50 hover:text-[#001969]"
          aria-label="Notifications"
        >
          <Bell size={19} />
        </button>

        <div className="relative" ref={menuRef}>
          <button
            onClick={() => setOpen(!open)}
            aria-expanded={open}
            aria-haspopup="menu"
            className="flex items-center gap-1.5 rounded-xl p-1.5 transition hover:bg-slate-50 sm:gap-3 sm:pr-2.5"
          >
            <span className="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-full bg-[#E8EEFF] text-sm font-bold text-[#001969]">
              {user?.avatarUrl ? (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  src={user.avatarUrl}
                  alt=""
                  className="h-full w-full object-cover"
                />
              ) : (
                initials || <User size={17} />
              )}
            </span>

            <span className="hidden text-left lg:block">
              <span className="block max-w-32 truncate text-sm font-semibold leading-tight text-slate-800">
                {user?.name ?? "…"}
              </span>
              <span className="block max-w-32 truncate text-xs text-slate-500">
                {user?.email ?? ""}
              </span>
            </span>

            <ChevronDown
              size={16}
              className={`text-slate-400 transition ${open ? "rotate-180" : ""}`}
            />
          </button>

          {open && (
            <div
              role="menu"
              className="absolute right-0 mt-2 w-56 max-w-[calc(100vw-24px)] overflow-hidden rounded-2xl border border-slate-200 bg-white p-1.5 shadow-lg"
            >
              <div className="border-b border-slate-100 px-3 py-2.5">
                <p className="truncate text-sm font-semibold text-slate-800">
                  {user?.name}
                </p>
                <p className="truncate text-xs text-slate-500">
                  {user?.email}
                </p>
              </div>

              <Link
                href="/dashboard/settings"
                onClick={() => setOpen(false)}
                role="menuitem"
                className="mt-1 flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-slate-600 hover:bg-slate-50 hover:text-[#001969]"
              >
                <Settings size={17} />
                Settings
              </Link>

              <button
                onClick={handleLogout}
                role="menuitem"
                className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-slate-600 hover:bg-red-50 hover:text-red-600"
              >
                <LogOut size={17} />
                Log Out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
