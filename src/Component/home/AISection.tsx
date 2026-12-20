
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
    <section
      id="about"
      className="relative overflow-hidden bg-white px-6 py-24"
    >
      {/* Background Decoration */}
      <div className="absolute -top-32 right-0 h-72 w-72 rounded-full bg-[#E9E2FF]/60 blur-[100px]" />
      <div className="absolute -bottom-32 left-0 h-72 w-72 rounded-full bg-[#E8EDFF]/60 blur-[100px]" />

      <div className="relative mx-auto max-w-7xl">

        {/* Heading */}
        <div className="mx-auto mb-16 max-w-2xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-[#E2D9FF] bg-[#F4F0FF] px-4 py-2 text-xs font-bold tracking-widest text-[#6547D9] uppercase">
            <Sparkles size={15} />
            AI-Powered Learning
          </span>

          <h2 className="mt-6 text-3xl font-extrabold tracking-tight text-[#111A35] md:text-5xl">
            Make Your Highlights{" "}
            <span className="text-[#7655E8]">
              Work Smarter
            </span>
          </h2>

          <p className="mt-5 text-base leading-8 text-[#64708A] md:text-lg">
            Your highlighted content becomes the foundation for
            personalized study materials that help you understand,
            practice, and remember.
          </p>
        </div>

        {/* AI Feature Cards */}
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {aiFeatures.map((feature, index) => {
            const Icon = feature.icon;

            return (
              <div
                key={feature.title}
                className="group relative overflow-hidden rounded-2xl border border-[#E6E0F5] bg-[#F8F6FF] p-7 transition-all duration-300 hover:-translate-y-2 hover:border-[#C7B5FF] hover:bg-white hover:shadow-[0_18px_40px_-15px_rgba(101,71,217,0.2)]"
              >
                {/* Decorative Number */}
                <span className="absolute right-6 top-6 text-xs font-extrabold tracking-widest text-[#D5C9F4]">
                  0{index + 1}
                </span>

                {/* Icon */}
                <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EAE3FF] text-[#6547D9] transition-all duration-300 group-hover:bg-[#7655E8] group-hover:text-white">
                  <Icon size={26} strokeWidth={1.9} />
                </div>

                {/* Content */}
                <h3 className="text-lg font-bold text-[#172044] transition-colors group-hover:text-[#6547D9]">
                  {feature.title}
                </h3>

                <p className="mt-3 text-sm leading-7 text-[#64708A]">
                  {feature.description}
                </p>

                {/* Bottom Accent */}
                <div className="absolute bottom-0 left-0 h-1 w-0 rounded-r-full bg-[#7655E8] transition-all duration-500 group-hover:w-full" />
              </div>
            );
          })}
        </div>

        {/* CTA */}
        <div className="mt-14 text-center">
          <Link
            href="/register"
            className="group inline-flex items-center gap-3 rounded-xl bg-[#7655E8] px-8 py-4 font-semibold text-white shadow-lg shadow-[#7655E8]/20 transition-all duration-300 hover:-translate-y-1 hover:bg-[#6547D9] hover:shadow-xl hover:shadow-[#7655E8]/30"
          >
            Start Learning
            <ArrowRight
              size={19}
              className="transition-transform duration-300 group-hover:translate-x-1"
            />
          </Link>
        </div>

      </div>
    </section>
  );
}
