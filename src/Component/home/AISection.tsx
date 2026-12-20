import Link from "next/link";
import {
  Sparkles,
  BookOpen,
  Brain,
  Layers,
  ClipboardList,
  ArrowRight,
} from "lucide-react";

const aiFeatures = [
  {
    icon: BookOpen,
    title: "Smart Summaries",
    description:
      "Turn your highlighted content into clear and concise summaries.",
  },
  {
    icon: Brain,
    title: "Concept Explanations",
    description:
      "Understand difficult topics through simple, AI-powered explanations.",
  },
  {
    icon: ClipboardList,
    title: "Practice Questions",
    description:
      "Generate questions from your highlights to test your understanding.",
  },
  {
    icon: Layers,
    title: "Flashcards",
    description:
      "Create flashcards from important concepts for effective revision.",
  },
];

export default function AISection() {
  return (
    <section id="about" className="bg-white py-24 text-white">
      <div className="max-w-7xl mx-auto px-6">

        <div className="text-center max-w-2xl mx-auto mb-14">
          <div className="inline-flex items-center gap-2 rounded-full bg-[#001969]/20 px-4 py-2 text-sm text-[#10056e] mb-5">
            <Sparkles size={16} />
            AI-Powered Learning
          </div>

          

          <p className="text-blue-900 leading-7">
            Your highlighted content becomes the foundation for personalized
            study materials that help you understand, practice, and remember.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {aiFeatures.map((feature) => {
            const Icon = feature.icon;

            return (
              <div
                key={feature.title}
                className="rounded-2xl border border-white/10 bg-white/5 p-6 hover:bg-white/10 transition"
              >
                <div className="w-12 h-12 rounded-xl bg-[#7665E8]/20 flex items-center justify-center mb-5">
                  <Icon size={24} className="text-[#A99EFF]" />
                </div>

                <h3 className="font-semibold text-lg mb-3">
                  {feature.title}
                </h3>

                <p className="text-sm text-blue-900 leading-6">
                  {feature.description}
                </p>
              </div>
            );
          })}
        </div>

        <div className="text-center mt-12">
          <Link
            href="/signup"
            className="inline-flex items-center gap-2 rounded-xl bg-[#7665E8] px-7 py-3 font-semibold hover:bg-[#6553D5] transition"
          >
            Start Learning
            <ArrowRight size={18} />
          </Link>
        </div>

      </div>
    </section>
  );
}