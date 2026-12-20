
"use client";

import { useState } from "react";
import Link from "next/link";

export default function LoginForm() {
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);

  return (
    <div className="w-full max-w-md rounded-2xl border border-gray-200 bg-white p-8 shadow-sm sm:p-10">

      {/* Heading */}
      <div className="mb-8 text-center">
        <h1 className="text-3xl font-bold text-[#18243A]">
          Welcome Back!
        </h1>
        <p className="mt-2 text-sm text-gray-600">
          Log in to continue your learning journey.
        </p>
      </div>

      <form className="space-y-5">

        {/* Email */}
        <div>
          <label className="mb-2 block text-sm font-semibold text-[#18243A]">
            Email Address
          </label>
          <input
            type="email"
            placeholder="Enter your email"
            autoComplete="email"
            required
            className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3 text-gray-900 placeholder:text-gray-400 outline-none transition focus:border-[#7665E8] focus:ring-2 focus:ring-[#7665E8]/20"
          />
        </div>

        {/* Password */}
        <div>
          <label className="mb-2 block text-sm font-semibold text-[#18243A]">
            Password
          </label>

          <div className="relative">
            <input
              type={showPassword ? "text" : "password"}
              placeholder="Enter your password"
              autoComplete="current-password"
              required
              className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3 pr-16 text-gray-900 placeholder:text-gray-400 outline-none transition focus:border-[#7665E8] focus:ring-2 focus:ring-[#7665E8]/20"
            />

            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-4 top-1/2 -translate-y-1/2 text-sm font-semibold text-[#7665E8]"
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>
        </div>

        {/* Remember Me and Forgot Password */}
        <div className="flex items-center justify-between gap-3 text-sm">

          <label className="flex cursor-pointer items-center gap-2 text-gray-600">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              className="h-4 w-4 accent-[#7665E8]"
            />
            Remember me
          </label>

          <Link
            href="/forgot-password"
            className="font-semibold text-[#7665E8] hover:underline"
          >
            Forgot password?
          </Link>

        </div>

        {/* Login Button */}
        <button
          type="submit"
          className="w-full rounded-lg bg-[#7665E8] py-3.5 font-semibold text-white transition hover:bg-[#6553D5] active:scale-[0.99]"
        >
          Log In
        </button>

      </form>

      {/* Signup Link */}
      <p className="mt-7 text-center text-sm text-gray-600">
        Don't have an account?{" "}
        <Link
          href="/signup"
          className="font-semibold text-[#7665E8] hover:underline"
        >
          Sign up
        </Link>
      </p>

    </div>
  );
}
