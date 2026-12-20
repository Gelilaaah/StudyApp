
import Navbar from "@/Component/home/Navbar";
import LoginForm from "../../Component/auth/LoginForm";

export default function LoginPage() {
  return (
    <><Navbar/>
    <main className="flex min-h-[calc(100vh-80px)] items-center justify-center bg-[#F8F9FC] px-4 py-12">
      <LoginForm />
    </main>
    </>
  );
}
