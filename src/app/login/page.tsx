"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock, Mail } from "lucide-react";
import { authService } from "@/lib/api/services";
import { setSession } from "@/lib/auth";
import { AuthShell, Field, FormError, SubmitButton } from "../../Component/auth/AuthShell";

// Only allow redirecting back to dashboard pages (prevents open redirects).
function safeNext(): string {
  const next = new URLSearchParams(window.location.search).get("next");
  return next && (next === "/dashboard" || next.startsWith("/dashboard/")) ? next : "/dashboard";
}

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!email.trim() || !password) {
      setError("Please enter your email and password.");
      return;
    }

    setBusy(true);
    try {
      const { token, user } = await authService.login({ email, password });
      setSession(token, user);
      router.replace(safeNext());
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed. Please try again.");
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title="Welcome back"
      subtitle="Log in to continue studying."
      footer={
        <>
          Don&apos;t have an account?{" "}
          <Link href="/register" className="font-semibold text-[#001969] hover:underline">
            Create one
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {error && <FormError message={error} />}
        <Field label="Email" icon={Mail} type="email" value={email} onChange={setEmail} placeholder="you@example.com" autoComplete="email" />
        <Field label="Password" icon={Lock} type="password" value={password} onChange={setPassword} placeholder="Your password" autoComplete="current-password" />
        <SubmitButton busy={busy}>{busy ? "Logging in…" : "Log In"}</SubmitButton>
      </form>

      <p className="mt-5 rounded-xl bg-slate-50 px-4 py-3 text-xs text-slate-500">
        Demo account (mock mode): <span className="font-semibold">demo@studyflow.com</span> / <span className="font-semibold">password123</span>
      </p>
    </AuthShell>
  );
}
