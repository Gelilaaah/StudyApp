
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
      className="bg-[#001969] px-6 py-24"
    >
      <div className="mx-auto max-w-7xl">

        {/* Heading */}
        <div className="mx-auto max-w-2xl text-center">
          <span className="text-sm font-bold tracking-widest text-[#7665E8] uppercase">
            Simple Process
          </span>

          <h2 className="mt-4 text-3xl font-bold md:text-4xl">
            How StudyFlow Works
          </h2>

          <p className="mt-5 leading-7 text-blue-300">
            Turn your learning materials into organized and
            personalized study resources in just a few steps.
          </p>
        </div>

        {/* Steps */}
        <div className="mt-16 grid gap-10 md:grid-cols-4">
          {steps.map((step) => (
            <div
              key={step.number}
              className="group relative text-center"
            >
              <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-2xl border border-purple-100 bg-white text-[#7665E8] shadow-sm transition group-hover:-translate-y-2 group-hover:bg-[#7665E8] group-hover:text-white">
                <step.icon size={32} />
              </div>

              <span className="mt-6 block text-sm font-bold text-purple-400">
                STEP {step.number}
              </span>

              <h3 className="mt-2 text-lg font-bold">
                {step.title}
              </h3>

              <p className="mt-3 text-sm leading-7 text-purple-400">
                {step.description}
              </p>
            </div>
          ))}
        </div>

      </div>
    </section>
  );
}
