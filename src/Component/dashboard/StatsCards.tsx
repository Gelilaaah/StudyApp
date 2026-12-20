
import { LucideIcon } from "lucide-react";

interface StatsCardProps {
  title: string;
  value: string | number;
  description: string;
  icon: LucideIcon;
}

export default function StatsCard({
  title,
  value,
  description,
  icon: Icon,
}: StatsCardProps) {
  return (
    <div className="bg-white border border-gray-200 rounded-2xl p-5 hover:shadow-md transition">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-gray-600">
          {title}
        </p>

        <div className="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center">
          <Icon size={21} className="text-[#001969]" />
        </div>
      </div>

      <h2 className="text-3xl font-bold text-gray-900 mt-4">
        {value}
      </h2>

      <p className="text-sm text-gray-600 mt-2">
        {description}
      </p>
    </div>
  );
}
