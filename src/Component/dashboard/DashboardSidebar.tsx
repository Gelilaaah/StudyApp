"use client";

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

function NavGroup({ label, links, pathname }: { label: string; links: typeof workspaceLinks; pathname: string }) {
  return (
    <div className="mb-8">
      <p className="mb-4 px-3 text-xs font-bold uppercase tracking-widest text-slate-400">{label}</p>
      <nav className="space-y-1">
        {links.map((link) => {
          const Icon = link.icon;
          const active = pathname === link.href;
          return (
            <Link
              key={link.name}
              href={link.href}
              className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-semibold transition-all ${
                active ? "bg-[#E8EEFF] text-[#001969]" : "text-slate-600 hover:bg-slate-50 hover:text-[#001969]"
              }`}
            >
              <Icon size={19} strokeWidth={2} />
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

  async function handleLogout() {
    try {
      await authService.logout();
    } catch {}
    clearSession();
    router.replace("/login");
    router.refresh();
  }

  return (
    <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col border-r border-slate-200 bg-white px-5 py-6">
      <Link href="/" className="mb-10 flex items-center gap-3 px-2">
        <div className="rounded-xl bg-[#001969] p-2.5 text-white">
          <BookOpen size={23} />
        </div>
        <span className="text-xl font-extrabold tracking-tight text-[#001969]">StudyFlow</span>
      </Link>

      <NavGroup label="Workspace" links={workspaceLinks} pathname={pathname} />
      <NavGroup label="AI Tools" links={aiLinks} pathname={pathname} />

      
    </aside>
  );
}
