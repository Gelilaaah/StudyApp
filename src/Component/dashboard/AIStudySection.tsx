
import {
  Sparkles,
  Highlighter,
  Brain,
  ClipboardList,
  BookOpen,
} from "lucide-react";

const features = [
  {
    icon: Highlighter,
    title: "Smart Highlighting",
    description: "Identify important sentences and key concepts automatically.",
  },
  {
    icon: Brain,
    title: "AI Summaries",
    description: "Turn lengthy chapters into simple study summaries.",
  },
  {
    icon: ClipboardList,
    title: "Practice Questions",
    description: "Generate questions to test your understanding.",
  },
  {
    icon: BookOpen,
    title: "Study Materials",
    description: "Create personalized revision materials from your documents.",
  },
];

export default function AIStudySection() {
  return (
    <section className="bg-[#001969] rounded-2xl p-6 md:p-8 text-white">
      <div className="flex items-center gap-2 mb-3">
        <Sparkles size={22} />
        <span className="text-sm font-semibold text-blue-100">
          AI-Powered Learning
        </span>
      </div>

      <h2 className="text-2xl font-bold">
        Study Smarter with AI
      </h2>

      <p className="text-blue-100 text-sm mt-2 max-w-xl">
        Let AI help you understand your documents, identify
        important concepts and prepare for your exams.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-7">
        {features.map((feature) => {
          const Icon = feature.icon;

          return (
            <div
              key={feature.title}
              className="bg-white/10 border border-white/15 rounded-xl p-4"
            >
              <Icon size={22} className="text-white mb-3" />

              <h3 className="font-semibold text-white">
                {feature.title}
              </h3>

              <p className="text-sm text-blue-100 mt-2 leading-relaxed">
                {feature.description}
              </p>
            </div>
          );
        })}
      </div>
    </section>
  );
}
