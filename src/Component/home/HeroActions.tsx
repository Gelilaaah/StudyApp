"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, LayoutDashboard, LogIn, LogOut } from "lucide-react";
import { authService } from "@/lib/api/services";
import { clearSession, hasSession } from "@/lib/auth";

const primary =
  "group flex items-center gap-3 rounded-xl bg-[#7655E8] px-7 py-4 font-semibold text-white shadow-lg shadow-[#7655E8]/30 transition-all duration-300 hover:-translate-y-1 hover:bg-[#6342D0] hover:shadow-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-[#001969]";
const secondary =
  "flex items-center gap-2.5 rounded-xl border border-[#64708E]/60 bg-[#202A48]/80 px-7 py-4 font-semibold text-white backdrop-blur transition-all duration-300 hover:border-[#A78BFA] hover:bg-[#303A5B] hover:text-[#C4B2FF] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-[#001969]";

// Buttons that match the visitor's state. The server always renders the
// logged-out buttons; after the page loads we check the session cookie and swap
// them if the visitor is already logged in.
export default function HeroActions() {
  const [loggedIn, setLoggedIn] = useState(false);

  useEffect(() => {
    setLoggedIn(hasSession());
  }, []);

  async function handleLogout() {
    try {
      await authService.logout();
    } catch {}
    clearSession();
    setLoggedIn(false);
  }

  return (
    <div className="mt-9 flex flex-wrap items-center gap-4">
      {loggedIn ? (
        <>
          <Link href="/dashboard" className={primary}>
            <LayoutDashboard size={19} />
            Go to Dashboard
            <ArrowRight size={19} className="transition-transform group-hover:translate-x-1" />
          </Link>
          <button type="button" onClick={handleLogout} className={secondary}>
            <LogOut size={18} />
            Log Out
          </button>
        </>
      ) : (
        <>
          <Link href="/register" className={primary}>
            Get Started
            <ArrowRight size={19} className="transition-transform group-hover:translate-x-1" />
          </Link>
          <Link href="/login" className={secondary}>
            <LogIn size={18} />
            Log In
          </Link>
        </>
      )}

      <Link
        href="#features"
        className="px-2 py-4 text-sm font-semibold text-[#C4C9DA] underline-offset-4 transition hover:text-white hover:underline"
      >
        Explore features
      </Link>
    </div>
  );
}
