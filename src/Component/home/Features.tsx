
import {
  FileUp,
  Highlighter,
  Layers,
  Brain,
  ArrowUpRight,
} from "lucide-react";

const features = [
  {
    icon: FileUp,
    title: "Multi-format Upload",
    description:
      "Upload PDF, Word, and PowerPoint documents in one convenient workspace.",
  },
  {
    icon: Highlighter,
    title: "Smart Highlighting",
    description:
      "Highlight important information or automatically detect existing highlights.",
  },
  {
    icon: Layers,
    title: "Chapter Organization",
    description:
      "Keep your extracted highlights organized by chapters and sections.",
  },
  {
    icon: Brain,
    title: "AI Study Assistant",
    description:
      "Transform your highlights into summaries, quizzes, and flashcards.",
  },
];

export default function Features() {
  return (
    <section
      id="features"
      className="relative overflow-hidden bg-white px-6 py-24"
    >
      {/* Background decoration */}
      <div className="absolute -top-32 right-0 h-80 w-80 rounded-full bg-[#D4C5F5]/50 blur-[100px]" />
      <div className="absolute -bottom-32 left-0 h-80 w-80 rounded-full bg-[#D9C9F3]/50 blur-[100px]" />

      <div className="relative mx-auto max-w-7xl">

        {/* Section Heading */}
        <div className="mx-auto max-w-2xl text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-[#D9CEFF] bg-white px-4 py-2 text-xs font-bold tracking-widest text-[#6547D9] uppercase shadow-sm">
            <span className="h-2 w-2 rounded-full bg-[#8060E8]" />
            Our Features
          </span>

          <h2 className="mt-6 text-3xl leading-tight font-extrabold tracking-tight text-[#21183D] md:text-5xl">
            Everything you need to{" "}
            <span className="text-[#6547D9]">
              study smarter
            </span>
          </h2>

          <p className="mt-5 text-base leading-8 text-[#625D73] md:text-lg">
            A unified platform designed to simplify how you organize,
            understand, and review your learning materials.
          </p>
        </div>

        {/* Feature Cards */}
        <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {features.map((feature, index) => (
            <div
              key={feature.title}
              className="group relative overflow-hidden rounded-2xl border border-[#E5DDFB] bg-white p-7 shadow-[0_8px_30px_-15px_rgba(75,48,145,0.15)] transition-all duration-300 hover:-translate-y-2 hover:border-[#BDAAFF] hover:shadow-[0_20px_45px_-15px_rgba(101,71,217,0.25)]"
            >
              {/* Hover background */}
              <div className="absolute -right-12 -top-12 h-32 w-32 rounded-full bg-[#EEE9FF] opacity-0 blur-2xl transition-opacity duration-300 group-hover:opacity-100" />

              {/* Icon */}
              <div className="relative mb-7 inline-flex rounded-2xl bg-[#EEE9FF] p-4 text-[#6547D9] transition-all duration-300 group-hover:bg-[#6547D9] group-hover:text-white group-hover:shadow-lg group-hover:shadow-[#6547D9]/25">
                <feature.icon size={27} strokeWidth={1.9} />
              </div>

              {/* Number */}
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-extrabold tracking-widest text-[#9B85DF]">
                  0{index + 1}
                </span>

                <ArrowUpRight
                  size={19}
                  className="text-[#C5B8E8] transition-all duration-300 group-hover:-translate-y-1 group-hover:translate-x-1 group-hover:text-[#6547D9]"
                />
              </div>

              {/* Content */}
              <h3 className="text-lg font-bold text-[#21183D] transition-colors group-hover:text-[#6547D9]">
                {feature.title}
              </h3>

              <p className="mt-3 text-sm leading-7 text-[#625D73]">
                {feature.description}
              </p>

              {/* Bottom accent */}
              <div className="absolute bottom-0 left-0 h-1 w-0 rounded-r-full bg-[#6547D9] transition-all duration-500 group-hover:w-full" />
            </div>
          ))}
        </div>

      </div>
    </section>
  );
}
