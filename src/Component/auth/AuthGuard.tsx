"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { hasSession } from "@/lib/auth";

export default function AuthGuard() {
  const router = useRouter();

  useEffect(() => {
    const check = () => {
      if (!hasSession()) router.replace("/login");
    };
    check();
    window.addEventListener("focus", check);
    return () => window.removeEventListener("focus", check);
  }, [router]);

  return null;
}