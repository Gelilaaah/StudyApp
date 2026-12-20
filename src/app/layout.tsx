
import type { Metadata } from "next";
import Navbar from "../Component/home/Navbar";
import "./globals.css";

export const metadata: Metadata = {
  title: "StudyFlow",
  description: "Your intelligent study companion.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen flex flex-col bg-[#F8F9FC]">
        <Navbar />
        <div className="flex-1">
          {children}
        </div>
      </body>
    </html>
  );
}
