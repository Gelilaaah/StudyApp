
"use client";

import Link from "next/link";
import { useState } from "react";
import { BookOpen, Menu, X, ArrowRight } from "lucide-react";

const navLinks = [
  { name: "Home", href: "/" },
  { name: "Features", href: "/#features" },
  { name: "How It Works", href: "/#how-it-works" },
  { name: "About", href: "/#about" },
];

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <nav className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/95 shadow-sm backdrop-blur-lg">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">

        {/* Logo */}
        <Link
          href="/"
          className="group flex items-center gap-2.5"
          onClick={() => setMenuOpen(false)}
        >
          <div className="rounded-xl bg-[#7665E8] p-2.5 text-white shadow-md shadow-purple-200 transition group-hover:rotate-[-5deg]">
            <BookOpen size={23} strokeWidth={2.2} />
          </div>

          <span className="text-xl font-extrabold tracking-tight text-[#18243A]">
            Study<span className="text-[#7665E8]">Flow</span>
          </span>
        </Link>

        {/* Desktop Navigation */}
        <div className="hidden items-center gap-9 md:flex">
          {navLinks.map((link) => (
            <Link
              key={link.name}
              href={link.href}
              className="text-sm font-semibold text-[#475569] transition-colors duration-200 hover:text-[#7665E8]"
            >
              {link.name}
            </Link>
          ))}
        </div>

        {/* Desktop Action */}
        <div className="hidden md:block">
          <Link
            href="/login"
            className="group flex items-center gap-2 rounded-xl bg-[#7665E8] px-5 py-3 text-sm font-bold text-white shadow-md shadow-purple-200 transition-all duration-200 hover:-translate-y-0.5 hover:bg-[#6251D0] hover:shadow-lg"
          >
            Get Started
            <ArrowRight
              size={16}
              className="transition-transform group-hover:translate-x-1"
            />
          </Link>
        </div>

        {/* Mobile Menu Button */}
        <button
          onClick={() => setMenuOpen(!menuOpen)}
          className="rounded-lg p-2 text-[#18243A] transition hover:bg-purple-50 hover:text-[#7665E8] md:hidden"
          aria-label={menuOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={menuOpen}
        >
          {menuOpen ? <X size={25} /> : <Menu size={25} />}
        </button>
      </div>

      {/* Mobile Navigation */}
      {menuOpen && (
        <div className="border-t border-slate-100 bg-white px-6 py-5 shadow-lg md:hidden">
          <div className="flex flex-col gap-5">
            {navLinks.map((link) => (
              <Link
                key={link.name}
                href={link.href}
                onClick={() => setMenuOpen(false)}
                className="text-sm font-semibold text-[#334155] transition hover:text-[#7665E8]"
              >
                {link.name}
              </Link>
            ))}

            <Link
              href="/login"
              onClick={() => setMenuOpen(false)}
              className="flex items-center justify-center gap-2 rounded-xl bg-[#7665E8] px-5 py-3 font-bold text-white transition hover:bg-[#6251D0]"
            >
              Get Started
              <ArrowRight size={16} />
            </Link>
          </div>
        </div>
      )}
    </nav>
  );
}
