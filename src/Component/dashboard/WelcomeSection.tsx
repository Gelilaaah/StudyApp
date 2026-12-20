
import { Sparkles } from "lucide-react";

export default function WelcomeSection() {
  return (
    <section className="flex flex-col gap-2">
      <div className="flex items-center gap-2 text-[#001969]">
        <Sparkles size={20} />
        <span className="text-sm font-semibold">Your Learning Space</span>
      </div>

      <h1 className="text-2xl md:text-3xl font-bold text-gray-900">
        Welcome back, Student!
      </h1>

      <p className="text-gray-600 text-sm md:text-base">
        Ready to continue learning? Pick up where you left off
        and make today productive.
      </p>
    </section>
  );
}
