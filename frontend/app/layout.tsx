import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/contexts/AuthContext";

export const metadata: Metadata = {
  title: "JobFit — AI Job Matching Platform",
  description:
    "Upload your CV, define your target role, and let AI find, analyze, and rank the best job opportunities for you — with personalized CV feedback for each position.",
  keywords: ["job matching", "CV analysis", "AI recruitment", "tuyển dụng", "JobFit"],
  openGraph: {
    title: "JobFit — AI Job Matching Platform",
    description: "AI-powered job search and CV optimization tool",
    type: "website",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="vi" className="dark">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      </head>
      <body className="antialiased">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
