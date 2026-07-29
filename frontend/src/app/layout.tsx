import "./globals.css";
import React from "react";
import { Cpu, ShieldCheck, Zap } from "lucide-react";

export const metadata = {
  title: "AIOS - Artificial Intelligence Operating System",
  description: "Enterprise Business Operations Automation via Autonomous AI Employees",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#0B0F19] text-gray-100 antialiased flex flex-col">
        {/* Navigation Bar */}
        <header className="sticky top-0 z-40 border-b border-gray-800 bg-[#0B0F19]/80 backdrop-blur-lg">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-xl bg-indigo-600 text-white shadow-lg shadow-indigo-600/40">
                <Cpu className="w-5 h-5" />
              </div>
              <div>
                <span className="font-extrabold text-lg tracking-tight bg-clip-text text-transparent bg-gradient-to-r from-white via-gray-200 to-indigo-400">
                  AIOS Core
                </span>
                <span className="ml-2 text-[10px] uppercase font-bold tracking-widest text-indigo-400 px-2 py-0.5 rounded bg-indigo-500/10 border border-indigo-500/20">
                  v1.0.0 Enterprise
                </span>
              </div>
            </div>

            <div className="flex items-center gap-4 text-xs">
              <div className="flex items-center gap-1.5 text-emerald-400 bg-emerald-500/10 px-3 py-1.5 rounded-full border border-emerald-500/20 font-medium">
                <ShieldCheck className="w-4 h-4" /> OmniRouter Active
              </div>
              <div className="flex items-center gap-1.5 text-indigo-400 bg-indigo-500/10 px-3 py-1.5 rounded-full border border-indigo-500/20 font-medium">
                <Zap className="w-4 h-4" /> 12 Employees Roster
              </div>
            </div>
          </div>
        </header>

        {/* Main Content */}
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {children}
        </main>

        {/* Footer */}
        <footer className="border-t border-gray-800 py-6 text-center text-xs text-gray-400">
          <p>© 2026 AIOS - Artificial Intelligence Operating System. All Rights Reserved.</p>
        </footer>
      </body>
    </html>
  );
}
