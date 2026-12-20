
import { FileText, CheckCircle2, Clock } from "lucide-react";

interface DocumentStatsProps {
  total: number;
  processed: number;
  processing: number;
}

export default function DocumentStats({
  total,
  processed,
  processing,
}: DocumentStatsProps) {
  const stats = [
    {
      title: "Total Documents",
      value: total,
      icon: FileText,
      color: "text-[#001969]",
      bg: "bg-blue-50",
    },
    {
      title: "Processed",
      value: processed,
      icon: CheckCircle2,
      color: "text-blue-700",
      bg: "bg-blue-50",
    },
    {
      title: "Processing",
      value: processing,
      icon: Clock,
      color: "text-amber-600",
      bg: "bg-amber-50",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      {stats.map((stat) => {
        const Icon = stat.icon;

        return (
          <div
            key={stat.title}
            className="flex items-center gap-4 rounded-xl border border-gray-100 bg-white p-5"
          >
            <div className={`flex h-12 w-12 items-center justify-center rounded-lg ${stat.bg}`}>
              <Icon size={22} className={stat.color} />
            </div>

            <div>
              <p className="text-sm text-gray-500">
                {stat.title}
              </p>
              <h2 className="text-2xl font-bold text-gray-900">
                {stat.value}
              </h2>
            </div>
          </div>
        );
      })}
    </div>
  );
}
