import Link from "next/link";
import { BookOpen } from "lucide-react";

export default function Footer() {
  return (
    <footer className="bg-[#18243A] text-white">
      <div className="max-w-7xl mx-auto px-6 py-12">

        <div className="flex flex-col md:flex-row justify-between gap-10">

          {/* Brand */}
          <div>
            <Link href="/" className="flex items-center gap-2 text-xl font-bold">
              <BookOpen className="text-[#7665E8]" />
              StudyFlow
            </Link>

            <p className="text-gray-400 mt-4 max-w-sm text-sm leading-6">
              Turn your learning materials into organized knowledge and
              smarter study experiences with AI.
            </p>
          </div>

          {/* Navigation */}
          <div>
            <h3 className="font-semibold mb-4">Explore</h3>

            <div className="flex flex-col gap-3 text-sm text-gray-400">
              <Link href="/" className="hover:text-white">Home</Link>
              <Link href="#features" className="hover:text-white">Features</Link>
              <Link href="#how-it-works" className="hover:text-white">
                How It Works
              </Link>
              <Link href="#about" className="hover:text-white">About</Link>
            </div>
          </div>

        </div>

        <div className="border-t border-gray-700 mt-10 pt-6 text-center">
          <p className="text-sm text-gray-400">
            © {new Date().getFullYear()} StudyFlow. All rights reserved.
          </p>
        </div>

      </div>
    </footer>
  );
}