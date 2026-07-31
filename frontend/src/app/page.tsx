"use client";

import React, { useState } from "react";
import { VoiceAssistant } from "../components/VoiceAssistant";
import { CEODashboard } from "../components/CEODashboard";
import { EmployeeDashboard } from "../components/EmployeeDashboard";
import { WorkflowDashboard } from "../components/WorkflowDashboard";
import { JarvisPanel } from "../components/JarvisPanel";
import { ConfirmationModal } from "../components/ConfirmationModal";
import { VoiceSettings } from "../components/VoiceSettings";
import { MobileCompanion } from "../components/MobileCompanion";
import { ThreeDBackground } from "../components/ThreeDBackground";
import { Layers, ShieldCheck, Users, Workflow, Terminal, Sun, Moon } from "lucide-react";

export default function CommandCenter() {
  const [activeTab, setActiveTab] = useState<"jarvis" | "ceo" | "employees" | "workflows">("jarvis");
  const [isLightMode, setIsLightMode] = useState(false);
  const [confirmationData, setConfirmationData] = useState<{ isOpen: boolean; action: string; details: string }>({
    isOpen: false,
    action: "",
    details: "",
  });

  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  const toggleTheme = () => {
    setIsLightMode(!isLightMode);
    document.documentElement.classList.toggle("light");
  };

  const triggerConfirmation = (action: string, details: string) => {
    setConfirmationData({ isOpen: true, action, details });
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto p-4 md:p-8 relative">
      <ThreeDBackground />
      {/* Header Banner */}
      <div className="glass-card rounded-3xl p-6 md:p-8 border border-gray-800 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-semibold mb-3">
              <Layers className="w-3.5 h-3.5" /> AIOS Command Center
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              AI Operating System Control Panel
            </h1>
            <p className="text-gray-400 text-xs sm:text-sm mt-2 max-w-2xl leading-relaxed">
              Automated operations console for managing specialized AI employees, parsing voice commands, and routing workflows via Manager AI.
            </p>
          </div>

          <div className="flex items-center gap-4">
            <button onClick={toggleTheme} className="p-2.5 rounded-xl bg-gray-900 border border-gray-850 hover:bg-gray-800 text-gray-400 hover:text-white transition-all">
              {isLightMode ? <Moon className="w-5 h-5 text-indigo-400" /> : <Sun className="w-5 h-5 text-amber-400" />}
            </button>
          </div>
        </div>
      </div>

      {/* Voice Assistant Panel */}
      <section>
        <VoiceAssistant onRequestConfirmation={triggerConfirmation} />
      </section>

      {/* Settings & Mobile widgets grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <VoiceSettings />
        <MobileCompanion backendUrl={backendUrl} />
      </div>

      {/* Dashboard Tab Navigation Bar */}
      <div className="flex border-b border-gray-800/80 gap-6 overflow-x-auto">
        <button
          onClick={() => setActiveTab("jarvis")}
          className={`pb-3 text-xs sm:text-sm font-bold uppercase tracking-wider flex items-center gap-2 border-b-2 transition-all flex-shrink-0 ${
            activeTab === "jarvis"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-gray-400 hover:text-gray-200"
          }`}
        >
          <Terminal className="w-4 h-4" /> Jarvis Console
        </button>
        <button
          onClick={() => setActiveTab("ceo")}
          className={`pb-3 text-xs sm:text-sm font-bold uppercase tracking-wider flex items-center gap-2 border-b-2 transition-all flex-shrink-0 ${
            activeTab === "ceo"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-gray-400 hover:text-gray-200"
          }`}
        >
          <ShieldCheck className="w-4 h-4" /> CEO Dashboard
        </button>
        <button
          onClick={() => setActiveTab("employees")}
          className={`pb-3 text-xs sm:text-sm font-bold uppercase tracking-wider flex items-center gap-2 border-b-2 transition-all flex-shrink-0 ${
            activeTab === "employees"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-gray-400 hover:text-gray-200"
          }`}
        >
          <Users className="w-4 h-4" /> AI Employees
        </button>
        <button
          onClick={() => setActiveTab("workflows")}
          className={`pb-3 text-xs sm:text-sm font-bold uppercase tracking-wider flex items-center gap-2 border-b-2 transition-all flex-shrink-0 ${
            activeTab === "workflows"
              ? "border-indigo-500 text-indigo-400"
              : "border-transparent text-gray-400 hover:text-gray-200"
          }`}
        >
          <Workflow className="w-4 h-4" /> n8n Workflows
        </button>
      </div>

      {/* Conditional Rendering of Dashboard Views */}
      <div className="py-2">
        {activeTab === "jarvis" && <JarvisPanel backendUrl={backendUrl} />}
        {activeTab === "ceo" && <CEODashboard backendUrl={backendUrl} />}
        {activeTab === "employees" && <EmployeeDashboard backendUrl={backendUrl} />}
        {activeTab === "workflows" && <WorkflowDashboard backendUrl={backendUrl} />}
      </div>

      {/* Human Approval Confirmation Modal */}
      <ConfirmationModal
        isOpen={confirmationData.isOpen}
        title={`Approve ${confirmationData.action}`}
        description={confirmationData.details}
        riskLevel="HIGH"
        onConfirm={() => {
          setConfirmationData((prev) => ({ ...prev, isOpen: false }));
          alert("Action approved by Administrator.");
        }}
        onCancel={() => setConfirmationData((prev) => ({ ...prev, isOpen: false }))}
      />
    </div>
  );
}
