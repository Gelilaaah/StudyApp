
import Link from "next/link";
import { BookOpen, Menu } from "lucide-react";

export default function Navbar() {
  return (
    <nav className="sticky top-0 z-50 border-b border-slate-200 bg-white/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">

        {/* Logo */}
        <Link href="/" className="flex items-center gap-2">
          <div className="rounded-xl bg-[#7665E8] p-2 text-white">
            <BookOpen size={23} />
          </div>
          <span className="text-xl font-bold">
            Study<span className="text-[#7665E8]">Flow</span>
          </span>
        </Link>

        {/* Navigation Links */}
        <div className="hidden items-center gap-8 text-sm font-medium text-slate-600 md:flex">
          <Link href="/" className="text-[#7665E8]">Home</Link>
          <Link href="#features" className="hover:text-[#7665E8]">Features</Link>
          <Link href="#how-it-works" className="hover:text-[#7665E8]">
            How It Works
          </Link>
          <Link href="#about" className="hover:text-[#7665E8]">About</Link>
        </div>

        {/* Get Started */}
        <Link
          href="/signup"
          className="hidden rounded-lg bg-[#7665E8] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#6251D0] md:block"
        >
          Get Started
        </Link>

        {/* Mobile Menu Icon */}
        <button className="md:hidden" aria-label="Open navigation menu">
          <Menu size={25} />
        </button>

      </div>
    </nav>
  );
}
