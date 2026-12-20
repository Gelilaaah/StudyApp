
"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Search,
  Bell,
  ChevronDown,
  UserRound,
  Settings,
  LogOut,
} from "lucide-react";

export default function DashboardHeader() {
  const [showProfile, setShowProfile] = useState(false);

  return (
    <header className="w-full bg-white border-b border-gray-200 px-4 md:px-8 py-4">
      <div className="flex items-center justify-between gap-4">

        {/* Back to Home */}
        <Link
          href="/"
          className="flex items-center gap-2 text-sm font-medium text-[#001969] hover:text-blue-700 transition whitespace-nowrap"
        >
          <ArrowLeft size={19} />
          <span className="hidden sm:inline">Back to Home</span>
        </Link>

        {/* Search */}
        <div className="relative flex-1 max-w-md">
          <Search
            size={19}
            className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400"
          />
          <input
            type="text"
            placeholder="Search documents, highlights..."
            className="w-full pl-11 pr-4 py-3 bg-gray-50 border border-gray-200 rounded-xl text-sm text-gray-800 placeholder:text-gray-400 outline-none focus:border-[#001969] focus:ring-2 focus:ring-[#001969]/10 transition"
          />
        </div>

        {/* Right Actions */}
        <div className="flex items-center gap-3">

          {/* Notifications */}
          <button
            aria-label="Notifications"
            className="relative p-3 rounded-xl text-gray-600 hover:bg-blue-50 hover:text-[#001969] transition"
          >
            <Bell size={21} />
            <span className="absolute top-2 right-2 w-2 h-2 bg-red-500 rounded-full border-2 border-white" />
          </button>

          {/* Profile */}
          <div className="relative">
            <button
              onClick={() => setShowProfile(!showProfile)}
              className="flex items-center gap-2 p-2 rounded-xl hover:bg-gray-50 transition"
            >
              <div className="w-10 h-10 rounded-full bg-[#001969] flex items-center justify-center text-white font-semibold">
                F
              </div>

              <div className="hidden md:block text-left">
                <p className="text-sm font-semibold text-gray-900">
                  Student
                </p>
                <p className="text-xs text-gray-500">
                  Free Account
                </p>
              </div>

              <ChevronDown size={16} className="text-gray-500 hidden md:block" />
            </button>

            {showProfile && (
              <div className="absolute right-0 top-full mt-3 w-52 bg-white border border-gray-200 rounded-xl shadow-lg py-2 z-50">
                <button className="flex items-center gap-3 w-full px-4 py-3 text-sm text-gray-700 hover:bg-blue-50">
                  <UserRound size={17} />
                  My Profile
                </button>

                <button className="flex items-center gap-3 w-full px-4 py-3 text-sm text-gray-700 hover:bg-blue-50">
                  <Settings size={17} />
                  Settings
                </button>

                <div className="border-t border-gray-100 my-1" />

                <button className="flex items-center gap-3 w-full px-4 py-3 text-sm text-red-500 hover:bg-red-50">
                  <LogOut size={17} />
                  Sign Out
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  );
}
