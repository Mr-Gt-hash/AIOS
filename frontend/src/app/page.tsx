"use client";

import React, { useState, useEffect } from "react";
import { VoiceAssistant } from "../components/VoiceAssistant";
import { CEODashboard } from "../components/CEODashboard";
import { EmployeeManager } from "../components/EmployeeManager";
import { WorkflowDashboardV2 } from "../components/WorkflowDashboardV2";
import { MissionControl } from "../components/MissionControl";

import { SaaSDashboard } from "../components/SaaSDashboard";
import { KnowledgeBase } from "../components/KnowledgeBase";
import { YouTubeDashboard } from "../components/YouTubeDashboard";
import { LaunchCenter } from "../components/LaunchCenter";
import { ConfirmationModal } from "../components/ConfirmationModal";
import { VoiceSettings } from "../components/VoiceSettings";
import { MobileCompanion } from "../components/MobileCompanion";
import { ThreeDBackground } from "../components/ThreeDBackground";
import { Layers, ShieldCheck, Users, Workflow, Terminal, Cpu, Clock, Activity, Zap, RefreshCw, Sun, Moon, Database, Tv, Server } from "lucide-react";

export default function CommandCenter() {
  const [activeTab, setActiveTab] = useState<"mission" | "ceo" | "employees" | "workflows" | "saas" | "knowledge" | "youtube" | "launch">("mission");
  const [isLightMode, setIsLightMode] = useState(false);
  const [timeStr, setTimeStr] = useState("");
  const [confirmationData, setConfirmationData] = useState<{ isOpen: boolean; action: string; details: string }>({
    isOpen: false,
    action: "",
    details: "",
  });

  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  // System time ticker
  useEffect(() => {
    const updateTime = () => {
      const d = new Date();
      setTimeStr(d.toTimeString().split(" ")[0]);
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  const toggleTheme = () => {
    setIsLightMode(!isLightMode);
    document.documentElement.classList.toggle("light");
  };

  const triggerConfirmation = (action: string, details: string) => {
    setConfirmationData({ isOpen: true, action, details });
  };

  return (
    <div className="min-h-screen text-white relative font-sans select-none pb-12 overflow-x-hidden">
      {/* 3D Moving Perspective Background Grid & Polygons */}
      <ThreeDBackground />

      {/* Cyber Tech Top Status Bar */}
      <header className="border-b border-indigo-500/20 bg-gray-950/80 backdrop-blur-md sticky top-0 z-30 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="p-1.5 rounded bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
            <Cpu className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <div className="text-[10px] text-gray-500 font-bold uppercase tracking-widest">AI Operating System</div>
            <div className="text-sm font-extrabold text-white flex items-center gap-1.5">
              AIOS Core Console <span className="text-[9px] px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-400 border border-indigo-500/25">v2.5.0</span>
            </div>
          </div>
        </div>

        {/* Real-time System Metrics */}
        <div className="hidden md:flex items-center gap-6 text-[10px] font-mono text-gray-400">
          <div className="flex items-center gap-1.5">
            <Zap className="w-3.5 h-3.5 text-indigo-400" />
            <span>LATENCY: <strong className="text-emerald-400">0ms (CACHED)</strong></span>
          </div>
          <div className="flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-purple-400" />
            <span>METRICS: <strong className="text-white">NOMINAL</strong></span>
          </div>
          <div className="flex items-center gap-1.5">
            <Clock className="w-3.5 h-3.5 text-cyan-400" />
            <span>TIME: <strong className="text-white font-bold">{timeStr}</strong></span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button onClick={toggleTheme} className="p-2 rounded bg-gray-900 border border-gray-800 text-gray-400 hover:text-white transition-all">
            {isLightMode ? <Moon className="w-4 h-4 text-indigo-400" /> : <Sun className="w-4 h-4 text-amber-400" />}
          </button>
        </div>
      </header>

      {/* Main Sci-Fi Tech Dashboard */}
      <main className="max-w-[1600px] mx-auto p-4 lg:p-6 grid grid-cols-1 xl:grid-cols-4 gap-6">
        
        {/* LEFT COLUMN: Voice Assistant, Settings, and Remote Diagnostics */}
        <div className="xl:col-span-1 space-y-6">
          {/* Voice Interface Card */}
          <div className="glass-card rounded-2xl p-5 border border-indigo-500/15 relative overflow-hidden">
            <div className="absolute top-0 right-0 w-24 h-24 bg-indigo-500/5 rounded-full blur-2xl pointer-events-none" />
            <div className="flex items-center gap-2 border-b border-gray-800 pb-3 mb-4">
              <Activity className="w-4 h-4 text-indigo-400" />
              <h3 className="text-xs font-bold text-gray-300 uppercase tracking-widest">Acoustic Parser</h3>
            </div>
            <VoiceAssistant onRequestConfirmation={triggerConfirmation} />
          </div>

          {/* Settings & Remote Sync Deck */}
          <div className="glass-card rounded-2xl p-5 border border-indigo-500/15">
            <div className="flex items-center gap-2 border-b border-gray-800 pb-3 mb-4">
              <Terminal className="w-4 h-4 text-indigo-400" />
              <h3 className="text-xs font-bold text-gray-300 uppercase tracking-widest">Interface Parameters</h3>
            </div>
            <div className="space-y-6">
              <VoiceSettings />
              <MobileCompanion backendUrl={backendUrl} />
            </div>
          </div>
        </div>

        {/* CENTER / RIGHT COLUMNS: Core Workspace Tabs and Dynamic Display Panels */}
        <div className="xl:col-span-3 space-y-6">
          {/* Navigation Bar themed as a glowing HUD menu */}
          <div className="glass-card rounded-2xl p-2.5 border border-indigo-500/15 flex items-center justify-between flex-wrap gap-2">
            <div className="flex gap-2">

              <button
                onClick={() => setActiveTab("mission")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "mission"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Cpu className="w-3.5 h-3.5" /> Mission Control
              </button>
              <button
                onClick={() => setActiveTab("ceo")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "ceo"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <ShieldCheck className="w-3.5 h-3.5" /> CEO Dashboard
              </button>
              <button
                onClick={() => setActiveTab("employees")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "employees"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Users className="w-3.5 h-3.5" /> AI Employees
              </button>
              <button
                onClick={() => setActiveTab("workflows")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "workflows"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Workflow className="w-3.5 h-3.5" /> n8n Workflows
              </button>
              <button
                onClick={() => setActiveTab("saas")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "saas"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Layers className="w-3.5 h-3.5" /> SaaS Portal
              </button>
              <button
                onClick={() => setActiveTab("knowledge")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "knowledge"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Database className="w-3.5 h-3.5" /> Knowledge Base
              </button>
              <button
                onClick={() => setActiveTab("youtube")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "youtube"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Tv className="w-3.5 h-3.5" /> YouTube Studio
              </button>
              <button
                onClick={() => setActiveTab("launch")}
                className={`px-4 py-2 text-xs font-bold uppercase tracking-widest rounded-xl transition-all flex items-center gap-2 border ${
                  activeTab === "launch"
                    ? "bg-indigo-600/15 border-indigo-500 text-indigo-300 shadow-md shadow-indigo-500/5"
                    : "border-transparent text-gray-400 hover:text-gray-200"
                }`}
              >
                <Server className="w-3.5 h-3.5" /> Launch Center
              </button>
            </div>
            
            <div className="text-[10px] font-mono text-indigo-400/60 font-bold px-3 py-1 bg-indigo-500/5 border border-indigo-500/10 rounded-lg">
              SYSTEM_SECURE_VERIFIED
            </div>
          </div>

          {/* Conditional Display Area */}
          <div className="py-2">

            {activeTab === "mission" && <MissionControl backendUrl={backendUrl} />}
            {activeTab === "ceo" && <CEODashboard backendUrl={backendUrl} />}
            {activeTab === "employees" && <EmployeeManager backendUrl={backendUrl} />}
            {activeTab === "workflows" && <WorkflowDashboardV2 backendUrl={backendUrl} />}
            {activeTab === "saas" && <SaaSDashboard backendUrl={backendUrl} />}
            {activeTab === "knowledge" && <KnowledgeBase backendUrl={backendUrl} />}
            {activeTab === "youtube" && <YouTubeDashboard backendUrl={backendUrl} />}
            {activeTab === "launch" && <LaunchCenter backendUrl={backendUrl} />}
          </div>
        </div>
      </main>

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
