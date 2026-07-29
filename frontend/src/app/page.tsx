"use client";

import React, { useState, useEffect } from "react";
import { VoiceAssistant } from "../components/VoiceAssistant";
import { EmployeeCard, EmployeeInfo } from "../components/EmployeeCard";
import { ConfirmationModal } from "../components/ConfirmationModal";
import { Layers, Activity, CheckCircle, BarChart3, RefreshCw } from "lucide-react";
import axios from "axios";

// Default fallback 12 AI Employees roster metadata
const DEFAULT_ROSTER: EmployeeInfo[] = [
  { employee_id: "emp-01-ceo", name: "CEO AI", purpose: "Strategic orchestrator, executive briefings synthesis & risk management.", responsibilities: ["Daily Briefings", "Goal Decomposition", "Risk Assessment"] },
  { employee_id: "emp-02-manager", name: "Manager AI", purpose: "Sprint velocity management & bottleneck resolution.", responsibilities: ["Sprint Tracking", "Task Velocity", "Dependency Fixes"] },
  { employee_id: "emp-03-research", name: "Research AI", purpose: "Market intelligence & competitor synthesis.", responsibilities: ["Web Research", "Competitor Audit", "Trend Analysis"] },
  { employee_id: "emp-04-youtube", name: "YouTube AI", purpose: "YouTube content growth & CTR analytics.", responsibilities: ["Channel Audit", "CTR Optimization", "Topic Strategy"] },
  { employee_id: "emp-05-script", name: "Script AI", purpose: "High-retention script writing & storyline hooks.", responsibilities: ["Hook Writing", "Story Structure", "Call to Actions"] },
  { employee_id: "emp-06-thumbnail", name: "Thumbnail AI", purpose: "Thumbnail visual concept & AI image prompts.", responsibilities: ["Visual Concept", "Text Overlay", "Image Prompts"] },
  { employee_id: "emp-07-seo", name: "SEO AI", purpose: "Search Engine Optimization & metadata indexation.", responsibilities: ["Keyword Research", "Title Tuning", "Search Indexing"] },
  { employee_id: "emp-08-marketing", name: "Marketing AI", purpose: "Multi-channel campaigns & ad copy generation.", responsibilities: ["Campaign Copy", "Ad Variants", "Social Growth"] },
  { employee_id: "emp-09-finance", name: "Finance AI", purpose: "Operational spend & token ROI optimization.", responsibilities: ["Token Audit", "Cost Savings", "ROI Calculation"] },
  { employee_id: "emp-10-sales", name: "Sales AI", purpose: "Lead qualification & outreach pipeline automation.", responsibilities: ["Lead Scoring", "Outreach Pitches", "Pipeline Speed"] },
  { employee_id: "emp-11-hr", name: "HR AI", purpose: "AI Employee performance reviews & skill alignment.", responsibilities: ["Agent Reviews", "Prompt Auditing", "Skill Alignment"] },
  { employee_id: "emp-12-support", name: "Customer Support AI", purpose: "Client inquiry triage & automated resolution.", responsibilities: ["Ticket Triage", "Issue Resolution", "Bug Escalation"] },
];

export default function CommandCenter() {
  const [roster, setRoster] = useState<EmployeeInfo[]>(DEFAULT_ROSTER);
  const [execLogs, setExecLogs] = useState<any[]>([]);
  const [confirmationData, setConfirmationData] = useState<{ isOpen: boolean; action: string; details: string }>({
    isOpen: false,
    action: "",
    details: "",
  });

  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  useEffect(() => {
    // Fetch live roster from backend API
    axios
      .get(`${backendUrl}/api/v1/employees/roster`)
      .then((res) => {
        if (res.data && res.data.roster) {
          setRoster(res.data.roster);
        }
      })
      .catch((err) => {
        console.warn("Using default roster fallback due to connection error:", err.message);
      });
  }, [backendUrl]);

  const handleTaskCompleted = (result: any) => {
    setExecLogs((prev) => [result, ...prev]);
  };

  const triggerConfirmation = (action: string, details: string) => {
    setConfirmationData({ isOpen: true, action, details });
  };

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <div className="glass-card rounded-3xl p-8 border border-gray-800 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 text-xs font-semibold mb-3">
              <Layers className="w-3.5 h-3.5" /> AIOS Command Center
            </div>
            <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
              AI Operating System Dashboard
            </h1>
            <p className="text-gray-400 text-sm mt-2 max-w-2xl leading-relaxed">
              Automate enterprise business operations with 12 specialized AI employees coordinated through n8n workflows and OmniRouter LLM Engine.
            </p>
          </div>

          <div className="flex items-center gap-4 border-l border-gray-800 pl-6">
            <div>
              <div className="text-2xl font-bold text-emerald-400">100%</div>
              <div className="text-xs text-gray-400 font-medium">System Health</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-indigo-400">12 / 12</div>
              <div className="text-xs text-gray-400 font-medium">Active Agents</div>
            </div>
          </div>
        </div>
      </div>

      {/* Voice Assistant Controls */}
      <section>
        <VoiceAssistant
          onTaskExecuted={handleTaskCompleted}
          onRequestConfirmation={triggerConfirmation}
        />
      </section>

      {/* AI Employees Roster Grid */}
      <section>
        <div className="flex items-center justify-between mb-5">
          <div className="flex items-center gap-2">
            <Activity className="w-5 h-5 text-indigo-400" />
            <h2 className="text-xl font-bold text-white">
              Autonomous AI Employees Roster (12 Modules)
            </h2>
          </div>
          <span className="text-xs text-gray-400 font-mono">
            ROSTER_COUNT: {roster.length}
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {roster.map((employee) => (
            <EmployeeCard
              key={employee.employee_id}
              employee={employee}
              onTaskCompleted={handleTaskCompleted}
            />
          ))}
        </div>
      </section>

      {/* Recent Execution Logs */}
      {execLogs.length > 0 && (
        <section className="glass-card rounded-2xl p-6 border border-gray-800">
          <div className="flex items-center gap-2 mb-4">
            <BarChart3 className="w-5 h-5 text-indigo-400" />
            <h3 className="text-lg font-bold text-white">Live Execution Audit Stream</h3>
          </div>

          <div className="space-y-3">
            {execLogs.slice(0, 5).map((log, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded-xl bg-gray-900/60 border border-gray-800/80 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2"
              >
                <div className="flex items-center gap-3">
                  <span className="font-bold text-indigo-400 px-2 py-0.5 rounded bg-indigo-500/10">
                    {log.employee_name}
                  </span>
                  <span className="text-gray-300 font-medium">Task ID: {log.task_id}</span>
                </div>
                <div className="flex items-center gap-4 text-gray-400">
                  <span className="text-emerald-400 font-semibold">{log.status}</span>
                  <span>{log.tokens_used} Tokens</span>
                  <span>{new Date(log.executed_at).toLocaleTimeString()}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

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
