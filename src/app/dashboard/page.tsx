
import WelcomeSection from "../../Component/dashboard/WelcomeSection";
import StatsCard from "../../Component/dashboard/StatsCards";

import {
  FileText,
  Highlighter,
  BookOpen,
  Brain,
} from "lucide-react";

export default function DashboardPage() {
  return (
    <div className="mx-auto max-w-7xl space-y-8">
      <WelcomeSection />

      <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <StatsCard
          title="Documents"
          value="12"
          description="Uploaded study materials"
          icon={FileText}
        />

        <StatsCard
          title="Highlights"
          value="48"
          description="Important concepts saved"
          icon={Highlighter}
        />

        <StatsCard
          title="Study Materials"
          value="8"
          description="AI-generated materials"
          icon={BookOpen}
        />

        <StatsCard
          title="Study Sessions"
          value="24"
          description="Total learning sessions"
          icon={Brain}
        />
      </section>
    </div>
  );
}
