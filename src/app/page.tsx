
import Navbar from "../Component/home/Navbar";
import Hero from "../components/home/Hero";
import Features from "../components/home/Features";
import HowItWorks from "../components/home/HowItWorks";
import AISection from "../components/home/AISection";
import Footer from "../components/home/Footer";

export default function Home() {
  return (
    <>
      <Navbar />
      <main>
        <Hero />
        <Features />
        <HowItWorks />
        <AISection />
      </main>
      <Footer />
    </>
  );
}
