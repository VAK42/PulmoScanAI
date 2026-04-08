import type { Metadata } from "next";
import { ThemeProvider } from "@/components/ThemeProvider";
import { Inter } from "next/font/google";
import AuthHydrator from "@/components/AuthHydrator";
import Navbar from "@/components/Navbar";
import "./globals.css";
const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});
export const metadata: Metadata = {
  title: "PulmoScan AI — Lung CT Cancer Detection",
  description: "AI-Powered Lung CT Scan Analysis For Early Cancer Detection. Upload Your CT Scans & Get Instant AI-Driven Nodule Detection, Risk Assessment, & Clinical Recommendations",
  keywords: "Lung Cancer, CT Scan, AI Detection, Nodule Detection, Medical Imaging, Pulmonology",
};
export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning className={`${inter.variable} antialiased`}>
      <body className="min-h-screen flex flex-col bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-200 transition-colors duration-300">
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
          <AuthHydrator />
          <Navbar />
          <div className="pt-20">
            {children}
          </div>
        </ThemeProvider>
      </body>
    </html>
  )
}