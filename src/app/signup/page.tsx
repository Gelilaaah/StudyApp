
import Navbar from "@/Component/home/Navbar";
import SignupForm from "../../Component/auth/SignupForm";

export default function SignupPage() {
  return (
    <><Navbar/>
    <main className="min-h-screen bg-[#F8F9FC] flex items-center justify-center px-4 py-12">
      <SignupForm />
    </main>
    </>
  );
}
