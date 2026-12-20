"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock, Mail, User } from "lucide-react";
import { authService } from "@/lib/api/services";
import { setSession } from "@/lib/auth";
import { AuthShell, Field, FormError, SubmitButton } from "../../Component/auth/AuthShell";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD = 8; // keep in sync with backend validation

type FieldErrors = Partial<Record<"name" | "email" | "password" | "confirm", string>>;

export default function RegisterPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function validate(): FieldErrors {
    const next: FieldErrors = {};
    if (!name.trim()) next.name = "Please enter your name.";
    if (!EMAIL_RE.test(email.trim())) next.email = "Please enter a valid email address.";
    if (password.length < MIN_PASSWORD) next.password = `Password must be at least ${MIN_PASSWORD} characters.`;
    if (confirm !== password) next.confirm = "Passwords do not match.";
    return next;
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setFormError(null);

    const found = validate();
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    setBusy(true);
    try {
      const { token, user } = await authService.register({ name, email, password });
      setSession(token, user);
      router.replace("/dashboard");
      router.refresh();
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Registration failed. Please try again.");
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title="Create your account"
      subtitle="Start turning your highlights into study material."
      footer={
        <>
          Already have an account?{" "}
          <Link href="/login" className="font-semibold text-[#001969] hover:underline">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {formError && <FormError message={formError} />}
        <Field label="Full name" icon={User} value={name} onChange={setName} placeholder="Your name" autoComplete="name" error={errors.name} />
        <Field label="Email" icon={Mail} type="email" value={email} onChange={setEmail} placeholder="you@example.com" autoComplete="email" error={errors.email} />
        <Field label="Password" icon={Lock} type="password" value={password} onChange={setPassword} placeholder={`At least ${MIN_PASSWORD} characters`} autoComplete="new-password" error={errors.password} />
        <Field label="Confirm password" icon={Lock} type="password" value={confirm} onChange={setConfirm} placeholder="Repeat your password" autoComplete="new-password" error={errors.confirm} />
        <SubmitButton busy={busy}>{busy ? "Creating account…" : "Create Account"}</SubmitButton>
      </form>
    </AuthShell>
  );
}
