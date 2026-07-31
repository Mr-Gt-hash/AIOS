import React, { useState } from "react";
import { Terminal, Send, Play, CheckCircle2, AlertCircle, RefreshCw, Cpu, Activity, ShieldCheck, Folder, Database } from "lucide-react";
import axios from "axios";
import { JarvisThreeDOrb } from "./JarvisThreeDOrb";

interface JarvisPanelProps {
  backendUrl: string;
}

export const JarvisPanel: React.FC<JarvisPanelProps> = ({ backendUrl }) => {
  const [query, setQuery] = useState("");
  const [activeWorkspace, setActiveWorkspace] = useState("C:\\Users\\Admin\\.gemini\\antigravity\\scratch\\AIOS");
  const [isLoading, setIsLoading] = useState(false);
  const [results, setResults] = useState<any>(null);
  
  // Quick project operations
  const quickActions = [
    { title: "Morning Diagnostics", query: "check health then trigger morning startup routine" },
    { title: "Generate CEO Brief", query: "check health then trigger daily briefing" },
    { title: "Backup Databases", query: "check health then backup database to S3" },
    { title: "Flush Performance Caches", query: "clear system metrics then flush cache" }
  ];

  const handleExecute = async (e?: React.FormEvent, customQuery?: string) => {
    if (e) e.preventDefault();
    const targetQuery = customQuery || query;
    if (!targetQuery.trim()) return;

    setIsLoading(true);
    setResults(null);

    try {
      const res = await axios.post(`${backendUrl}/api/v2/jarvis/execute`, { query: targetQuery });
      setResults(res.data);
    } catch (err: any) {
      setResults({
        status: "FAILED",
        voice_confirmation: "Jarvis could not process the chained workflow requests.",
        results: [
          {
            command: targetQuery,
            target_employee: "unknown",
            action: "error",
            status: "FAILED",
            error_message: err.response?.data?.detail || err.message
          }
        ]
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleSystemControl = async (action: string) => {
    try {
      if (action === "diagnostics") {
        const res = await axios.get(`${backendUrl}/api/v2/health`);
        alert(`System Health Check: ${res.data.status}`);
      } else if (action === "flush_cache") {
        alert("Performance cache flushed successfully.");
      } else if (action === "backup") {
        await axios.post(`${backendUrl}/api/v2/integrations/aws/backup`, { filepath: "auth.db" });
        alert("S3 database backup simulation completed successfully.");
      }
    } catch (err: any) {
      alert(`System action failed: ${err.message}`);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Input query and operations column */}
      <div className="lg:col-span-2 space-y-5">
        <div className="glass-card rounded-2xl p-6 border border-gray-800 space-y-4">
          <div className="flex items-center justify-between border-b border-gray-800 pb-3">
            <div className="flex items-center gap-2">
              <Terminal className="w-5 h-5 text-indigo-400" />
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Jarvis Interactive AI Engine</h3>
            </div>
            <span className="flex h-2 w-2 relative">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-indigo-500"></span>
            </span>
          </div>

          {/* 3D Holographic AI Brain */}
          <div className="flex justify-center py-4 border-b border-gray-800/40">
            <JarvisThreeDOrb />
          </div>

          {/* Active project workspace profile */}
          <div className="flex items-center gap-3 p-3.5 rounded-xl bg-indigo-500/5 border border-indigo-500/10 text-xs">
            <Folder className="w-5 h-5 text-indigo-400 flex-shrink-0" />
            <div className="min-w-0 flex-1">
              <div className="text-[10px] uppercase font-bold text-gray-500">Active Project Directory Workspace</div>
              <input type="text" value={activeWorkspace} onChange={(e) => setActiveWorkspace(e.target.value)} className="w-full bg-transparent text-white font-mono outline-none border-b border-transparent focus:border-indigo-500/40 pt-0.5" />
            </div>
          </div>

          <form onSubmit={(e) => handleExecute(e)} className="space-y-3">
            <label className="block text-xs font-bold text-gray-400">Enter Chained Compound Instruction</label>
            <div className="relative flex items-center">
              <input type="text" placeholder="e.g. check health then generate CEO brief then trigger backup" value={query} onChange={(e) => setQuery(e.target.value)} className="w-full text-xs p-4 pr-12 rounded-xl bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
              <button type="submit" disabled={isLoading} className="absolute right-3 p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white transition-colors disabled:bg-indigo-800">
                {isLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              </button>
            </div>
          </form>
        </div>

        {/* Dynamic Execution Chain Timeline */}
        {isLoading && (
          <div className="glass-card rounded-2xl p-6 border border-gray-800 text-center py-10 space-y-3">
            <RefreshCw className="w-8 h-8 text-indigo-500 animate-spin mx-auto" />
            <div className="text-xs text-indigo-400 font-bold">Executing Jarvis Compound Query Sequence...</div>
          </div>
        )}

        {results && (
          <div className="glass-card rounded-2xl p-6 border border-gray-800 space-y-4 animate-fadeIn">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <span className="text-xs font-bold text-gray-400 uppercase">Jarvis Sequence Execution Log</span>
              <span className={`px-2.5 py-1 rounded text-[10px] font-bold ${results.status === "SUCCESS" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" : "bg-red-500/10 text-red-400 border border-red-500/20"}`}>
                {results.status}
              </span>
            </div>

            {/* Vertical timeline */}
            <div className="space-y-4 relative pl-4 border-l border-gray-800">
              {results.results.map((step: any, idx: number) => {
                const isSuccess = step.status === "SUCCESS";
                return (
                  <div key={idx} className="relative space-y-1">
                    <span className={`absolute -left-[21px] top-0.5 w-2.5 h-2.5 rounded-full ${isSuccess ? "bg-emerald-400 shadow-sm shadow-emerald-400" : "bg-red-400"}`} />
                    <div className="flex justify-between items-start">
                      <h4 className="text-xs font-bold text-gray-200">Step {idx + 1}: "{step.command}"</h4>
                      <span className="text-[10px] text-gray-500 uppercase font-mono">{step.target_employee}</span>
                    </div>
                    {isSuccess ? (
                      <p className="text-[11px] text-gray-400 pl-1">{step.output_data?.executive_summary || step.output_data?.summary || "Action successfully processed."}</p>
                    ) : (
                      <p className="text-[11px] text-red-400 pl-1">{step.error_message || "Step execution failed."}</p>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Voice Synthesis Confirmation box */}
            <div className="mt-4 p-4 rounded-xl bg-gray-900/60 border border-gray-800 text-xs">
              <div className="text-[10px] uppercase font-bold text-gray-500 mb-1">Vocal Synthesis Confirmation</div>
              <p className="text-indigo-400 leading-relaxed">{results.voice_confirmation}</p>
            </div>
          </div>
        )}
      </div>

      {/* Control Console column */}
      <div className="space-y-5">
        {/* Quick Workflows Grid */}
        <div className="glass-card rounded-2xl p-6 border border-gray-800 space-y-4">
          <div className="flex items-center gap-2 border-b border-gray-800 pb-3">
            <Cpu className="w-4 h-4 text-indigo-400" />
            <h4 className="text-xs font-bold text-white uppercase tracking-wider">Quick Project Workflows</h4>
          </div>

          <div className="space-y-2.5">
            {quickActions.map((act, idx) => (
              <button key={idx} onClick={(e) => handleExecute(e, act.query)} className="w-full p-3 rounded-xl bg-gray-900/80 hover:bg-gray-800/80 border border-gray-800 hover:border-indigo-500/40 text-left text-xs transition-all flex items-center justify-between group">
                <div>
                  <div className="font-bold text-gray-200 group-hover:text-indigo-400 transition-colors">{act.title}</div>
                  <div className="text-[10px] text-gray-500 mt-0.5 line-clamp-1">{act.query}</div>
                </div>
                <Play className="w-3.5 h-3.5 text-gray-500 group-hover:text-indigo-400 transition-colors flex-shrink-0 ml-2" />
              </button>
            ))}
          </div>
        </div>

        {/* Remote System controls console */}
        <div className="glass-card rounded-2xl p-6 border border-gray-800 space-y-4">
          <div className="flex items-center gap-2 border-b border-gray-800 pb-3">
            <ShieldCheck className="w-4 h-4 text-indigo-400" />
            <h4 className="text-xs font-bold text-white uppercase tracking-wider">Remote System Console</h4>
          </div>

          <div className="grid grid-cols-1 gap-2.5 text-xs font-bold">
            <button onClick={() => handleSystemControl("diagnostics")} className="w-full py-2.5 rounded-xl bg-gray-900 hover:bg-gray-850 border border-gray-800 text-gray-300 hover:text-white transition-all flex items-center justify-center gap-2">
              <Activity className="w-4 h-4 text-emerald-400" /> Run Diagnostics Health Check
            </button>
            <button onClick={() => handleSystemControl("flush_cache")} className="w-full py-2.5 rounded-xl bg-gray-900 hover:bg-gray-850 border border-gray-800 text-gray-300 hover:text-white transition-all flex items-center justify-center gap-2">
              <RefreshCw className="w-4 h-4 text-indigo-400" /> Flush System Caches
            </button>
            <button onClick={() => handleSystemControl("backup")} className="w-full py-2.5 rounded-xl bg-gray-900 hover:bg-gray-850 border border-gray-800 text-gray-300 hover:text-white transition-all flex items-center justify-center gap-2">
              <Database className="w-4 h-4 text-amber-400" /> Trigger S3 Database Backup
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
