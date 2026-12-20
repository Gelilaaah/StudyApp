
import Hero from "../Component/home/Hero";
import Features from "../Component/home/Features";
import HowItWorks from "../Component/home/HowItWorks";
import AISection from "../Component/home/AISection";
import Footer from "../Component/home/Footer";
import Navbar from "@/Component/home/Navbar";

export default function Home() {
  return (
    <div>
      
      <Navbar/>
      <main>
        <Hero />
        <Features />
        <HowItWorks />
        <AISection />
      </main>

      <Footer />
    </div>
  );
}