
import {
  Upload,
  Highlighter,
  FolderOpen,
  Sparkles,
} from "lucide-react";

const steps = [
  {
    number: "01",
    icon: Upload,
    title: "Upload Documents",
    description:
      "Upload your PDF, Word, or PowerPoint learning materials.",
  },
  {
    number: "02",
    icon: Highlighter,
    title: "Highlight & Extract",
    description:
      "Highlight important information or detect existing highlights automatically.",
  },
  {
    number: "03",
    icon: FolderOpen,
    title: "Organize & Review",
    description:
      "Save your highlights and organize them by chapters and sections.",
  },
  {
    number: "04",
    icon: Sparkles,
    title: "Study with AI",
    description:
      "Generate summaries, flashcards, and practice questions from your highlights.",
  },
];

export default function HowItWorks() {
  return (
    <section
      id="how-it-works"
      className="relative overflow-hidden bg-[#001969] px-6 py-24"
    >
      {/* Background Decoration */}
      <div className="absolute -top-32 left-1/4 h-72 w-72 rounded-full bg-[#6547D9]/20 blur-[100px]" />
      <div className="absolute -bottom-32 right-0 h-72 w-72 rounded-full bg-[#8B7BFF]/20 blur-[100px]" />

      <div className="relative mx-auto max-w-7xl">

        {/* Heading */}
        <div className="mx-auto max-w-2xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-[#8B9FEA]/30 bg-[#102B78] px-4 py-2 text-xs font-bold tracking-widest text-[#C4B5FD] uppercase">
            <span className="h-2 w-2 rounded-full bg-[#A78BFA]" />
            Simple Process
          </span>

          <h2 className="mt-6 text-3xl font-extrabold tracking-tight text-white md:text-5xl">
            How StudyFlow{" "}
            <span className="text-[#B9A2FF]">Works</span>
          </h2>

          <p className="mt-5 text-base leading-8 text-[#C4D0ED] md:text-lg">
            Turn your learning materials into organized and
            personalized study resources in just a few simple steps.
          </p>
        </div>

        {/* Steps */}
        <div className="relative mt-20 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">

          {/* Connecting Line */}
          <div className="absolute left-[12%] right-[12%] top-10 hidden h-px bg-[#8497D8]/50 lg:block" />

          {steps.map((step) => (
            <div
              key={step.number}
              className="group relative rounded-2xl border border-[#5269A8]/40 bg-[#0B2878] p-7 text-center shadow-[0_10px_35px_-15px_rgba(0,0,0,0.4)] transition-all duration-300 hover:-translate-y-2 hover:border-[#A78BFA]/60 hover:bg-[#102F86] hover:shadow-[0_20px_45px_-15px_rgba(0,0,0,0.5)]"
            >
              {/* Icon */}
              <div className="relative z-10 mx-auto flex h-20 w-20 items-center justify-center rounded-2xl border border-[#A78BFA]/20 bg-[#263F91] text-[#C4B5FD] transition-all duration-300 group-hover:bg-[#7655E8] group-hover:text-white">
                <step.icon size={30} strokeWidth={1.8} />
              </div>

              {/* Step Number */}
              <span className="mt-7 block text-xs font-extrabold tracking-[0.2em] text-[#B9A2FF]">
                STEP {step.number}
              </span>

              {/* Content */}
              <h3 className="mt-3 text-lg font-bold text-white transition-colors group-hover:text-[#C4B5FD]">
                {step.title}
              </h3>

              <p className="mt-3 text-sm leading-7 text-[#C4D0ED]">
                {step.description}
              </p>

              {/* Bottom Accent */}
              <div className="absolute bottom-0 left-1/2 h-1 w-0 -translate-x-1/2 rounded-t-full bg-[#A78BFA] transition-all duration-500 group-hover:w-2/3" />
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
