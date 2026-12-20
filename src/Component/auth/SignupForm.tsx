
"use client";

import { useState } from "react";
import Link from "next/link";

export default function SignupForm() {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  return (
    <div className="w-full max-w-md rounded-2xl border border-gray-200 bg-white p-8 shadow-sm sm:p-10">

      {/* Heading */}
      <div className="mb-8 text-center">
        <h1 className="text-3xl font-bold text-[#18243A]">
          Create an account
        </h1>
        <p className="mt-2 text-sm text-gray-600">
          Join StudyFlow and make studying smarter.
        </p>
      </div>

      {/* Form */}
      <form className="space-y-5">

        {/* Full Name */}
        <div>
          <label className="mb-2 block text-sm font-semibold text-[#18243A]">
            Full Name
          </label>
          <input
            type="text"
            placeholder="Enter your full name"
            autoComplete="name"
            required
            className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3 text-gray-900 placeholder:text-gray-400 outline-none transition focus:border-[#7665E8] focus:ring-2 focus:ring-[#7665E8]/20"
          />
        </div>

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
              placeholder="Create a password"
              autoComplete="new-password"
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

        {/* Confirm Password */}
        <div>
          <label className="mb-2 block text-sm font-semibold text-[#18243A]">
            Confirm Password
          </label>

          <div className="relative">
            <input
              type={showConfirmPassword ? "text" : "password"}
              placeholder="Confirm your password"
              autoComplete="new-password"
              required
              className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3 pr-16 text-gray-900 placeholder:text-gray-400 outline-none transition focus:border-[#7665E8] focus:ring-2 focus:ring-[#7665E8]/20"
            />

            <button
              type="button"
              onClick={() =>
                setShowConfirmPassword(!showConfirmPassword)
              }
              className="absolute right-4 top-1/2 -translate-y-1/2 text-sm font-semibold text-[#7665E8]"
            >
              {showConfirmPassword ? "Hide" : "Show"}
            </button>
          </div>
        </div>

        {/* Submit */}
        <button
          type="submit"
          className="w-full rounded-lg bg-[#7665E8] py-3.5 font-semibold text-white transition hover:bg-[#6553D5] active:scale-[0.99]"
        >
          Create Account
        </button>
      </form>

      {/* Login Link */}
      <p className="mt-7 text-center text-sm text-gray-600">
        Already have an account?{" "}
        <Link
          href="/login"
          className="font-semibold text-[#7665E8] hover:underline"
        >
          Log in
        </Link>
      </p>

    </div>
  );
}
