import { Suspense, type ReactNode } from "react";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import AuthGuard from "../../Component/auth/AuthGuard";
import DashboardHeader from "../../Component/dashboard/DashboardHeader";
import DashboardSidebar from "../../Component/dashboard/DashboardSidebar";

// Renders nothing; it only redirects when there is no session cookie.
async function SessionGate() {
  const token = (await cookies()).get("studyflow_token")?.value;
  if (!token) redirect("/login");
  return null;
}

export default function DashboardLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <div className="min-h-screen bg-[#F7F9FD]">
      <DashboardHeader />

      <div className="flex">
        <DashboardSidebar />

        <main className="flex-1 min-w-0 min-h-screen p-4 md:p-8">
          <Suspense fallback={null}>
            <SessionGate />
          </Suspense>
          <AuthGuard />
          {children}
        </main>
      </div>
    </div>
  );
}