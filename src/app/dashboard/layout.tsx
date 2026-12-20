
import DashboardHeader from "../../Component/dashboard/DashboardHeader";
import DashboardSidebar from "../../Component/dashboard/DashboardSidebar";

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="min-h-screen bg-[#F7F9FD]">
      <DashboardHeader />

      <div className="flex">
        <DashboardSidebar />

        <main className="flex-1 min-w-0 min-h-screen p-4 md:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}
