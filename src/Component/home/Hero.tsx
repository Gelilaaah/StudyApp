
import Link from "next/link";
import {
  ArrowRight,
  Sparkles,
  FileText,
  Highlighter,
  Brain,
} from "lucide-react";

export default function Hero() {
  return (
    <section className="relative overflow-hidden bg-[#001969] px-6 py-10 md:py-16">

      {/* Background decoration */}
      <div className="absolute -top-32 right-0 h-96 w-96 rounded-full bg-[#6547D9]/25 blur-[110px]" />
      <div className="absolute bottom-0 left-0 h-80 w-80 rounded-full bg-[#3155A4]/25 blur-[100px]" />

      <div className="relative mx-auto grid max-w-7xl items-center gap-16 lg:grid-cols-2">

        {/* Hero Content */}
        <div>
          <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-[#A78BFA]/30 bg-[#252D4C] px-4 py-2 text-sm font-semibold text-[#C4B2FF]">
            <Sparkles size={16} />
            Your smarter way to study
          </div>

          <h1 className="max-w-xl text-5xl leading-[1.15] font-extrabold tracking-tight text-white md:text-6xl">
            Study smarter.
            <span className="block text-[#B9A2FF]">
              Remember more.
            </span>
          </h1>

          <p className="mt-7 max-w-lg text-lg leading-8 text-[#C4C9DA]">
            Transform your learning materials into organized,
            personalized study resources. Highlight what matters,
            organize your knowledge, and let AI make studying easier.
          </p>

          <div className="mt-9 flex flex-wrap gap-4">
            <Link
              href="/register"
              className="group flex items-center gap-3 rounded-xl bg-[#7655E8] px-7 py-4 font-semibold text-white shadow-lg shadow-[#7655E8]/30 transition-all duration-300 hover:-translate-y-1 hover:bg-[#6342D0] hover:shadow-xl"
            >
              Get Started
              <ArrowRight
                size={19}
                className="transition-transform group-hover:translate-x-1"
              />
            </Link>

            <Link
              href="#features"
              className="rounded-xl border border-[#64708E]/60 bg-[#202A48] px-7 py-4 font-semibold text-white transition-all duration-300 hover:border-[#A78BFA] hover:bg-[#303A5B] hover:text-[#C4B2FF]"
            >
              Explore Features
            </Link>
          </div>
        </div>

        {/* Visual Preview */}
        <div className="relative">

          <div className="absolute -right-10 -top-10 h-64 w-64 rounded-full bg-[#7655E8]/30 blur-3xl" />
          <div className="absolute -bottom-10 -left-10 h-64 w-64 rounded-full bg-[#4168BD]/25 blur-3xl" />

          <div className="relative rounded-[28px] border border-[#E5DDFB] bg-white p-6 shadow-[0_25px_70px_-20px_rgba(0,0,0,0.4)] md:p-8">

            <div className="flex items-center justify-between border-b border-[#EEEAF6] pb-5">
              <div>
                <h3 className="font-bold text-[#21183D]">
                  Your Study Space
                </h3>
                <p className="mt-1 text-xs text-[#827B95]">
                  Everything in one place
                </p>
              </div>

              <div className="rounded-xl bg-[#EEE9FF] p-2">
                <Sparkles className="text-[#6547D9]" size={23} />
              </div>
            </div>

            <div className="mt-6 space-y-4">

              {/* Document */}
              <div className="flex items-center gap-3 rounded-xl border border-[#EAE6F2] bg-[#F8F7FC] p-4">
                <div className="rounded-lg bg-[#FFE8E8] p-2">
                  <FileText className="text-[#E34F63]" size={23} />
                </div>
                <div>
                  <p className="text-sm font-bold text-[#30284B]">
                    Introduction to AI.pdf
                  </p>
                  <p className="mt-1 text-xs text-[#827B95]">
                    PDF · 24 pages
                  </p>
                </div>
              </div>

              {/* Highlight one */}
              <div className="rounded-xl border border-[#F3D986] border-l-[5px] border-l-[#E8B936] bg-[#FFF9E8] p-4">
                <p className="text-sm leading-6 font-medium text-[#51401D]">
                  Artificial Intelligence enables machines to perform
                  tasks that normally require human intelligence.
                </p>
                <p className="mt-2 text-xs font-medium text-[#9A7931]">
                  Chapter 01 · Highlighted text
                </p>
              </div>

              {/* Highlight two */}
              <div className="rounded-xl border border-[#D9CEFF] border-l-[5px] border-l-[#8060E8] bg-[#F2EEFF] p-4">
                <p className="text-sm leading-6 font-medium text-[#392B67]">
                  Machine learning allows systems to learn from data.
                </p>
                <p className="mt-2 text-xs font-medium text-[#765CC0]">
                  Chapter 02 · Highlighted text
                </p>
              </div>

              {/* AI Assistant */}
              <div className="flex items-center gap-3 rounded-xl bg-[#21183D] p-4 text-white shadow-lg shadow-[#21183D]/15">
                <div className="rounded-lg bg-[#6547D9] p-2">
                  <Brain className="text-white" size={23} />
                </div>

                <div>
                  <p className="text-sm font-bold">
                    AI Study Assistant
                  </p>
                  <p className="mt-1 text-xs text-[#C8BDEB]">
                    Generate quizzes and flashcards
                  </p>
                </div>

                <Highlighter
                  className="ml-auto text-[#C4A9FF]"
                  size={22}
                />
              </div>

            </div>
          </div>
        </div>

      </div>
    </section>
  );
}
