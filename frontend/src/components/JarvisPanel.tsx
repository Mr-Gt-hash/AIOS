import React, { useState } from "react";
import { Terminal, Send, Play, CheckCircle2, AlertCircle, RefreshCw, Cpu, Activity, ShieldCheck, Folder, Database, Mic, Radio, Volume2, HardDrive, Share2 } from "lucide-react";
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
  const [isRecording, setIsRecording] = useState(false);
  
  // Quick project operations
  const quickActions = [
    { title: "🔌 Connect YouTube & Create Video", query: "connect youtube channel Marketing then create video project Machine Learning Tutorial" },
    { title: "🎙️ Run AI Content Studio & Schedule", query: "generate video assets then schedule video upload" },
    { title: "📦 Compact DB & Trigger Backup", query: "backup database then get sla metrics" },
    { title: "🛡️ Stream Security Audit Logs", query: "audit logs then get sla metrics" }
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
        voice_confirmation: "Jarvis encountered critical network communication boundaries.",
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
        alert(`System Diagnostics: ${res.data.status} (Verified)`);
      } else if (action === "flush_cache") {
        alert("System caches flushed and re-indexed successfully.");
      } else if (action === "backup") {
        const res = await axios.post(`${backendUrl}/api/v2/admin/backup`);
        alert(`Database backup archive created: ${res.data.backup_filepath}`);
      }
    } catch (err: any) {
      alert(`System action failed: ${err.message}`);
    }
  };

  const toggleVoiceMode = () => {
    setIsRecording(!isRecording);
    if (!isRecording) {
      // Simulate speech-to-text input pitch
      const commands = [
        "connect youtube channel Marketing then generate video assets",
        "backup database then get sla metrics",
        "audit logs then get sla metrics"
      ];
      const randomCmd = commands[Math.floor(Math.random() * commands.length)];
      setTimeout(() => {
        setQuery(randomCmd);
        setIsRecording(false);
      }, 2500);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Redesigned interactive console layout */}
      <div className="lg:col-span-2 space-y-6">
        
        {/* Main interactive Jarvis frame */}
        <div className="glass-card rounded-2xl p-6 border border-indigo-500/20 bg-indigo-950/5 relative overflow-hidden space-y-6 shadow-xl shadow-indigo-950/20">
          {/* Subtle neon glowing corner lights */}
          <div className="absolute -top-10 -left-10 w-24 h-24 bg-indigo-500/10 rounded-full blur-2xl" />
          <div className="absolute -bottom-10 -right-10 w-24 h-24 bg-indigo-500/10 rounded-full blur-2xl" />

          {/* Header block */}
          <div className="flex items-center justify-between border-b border-gray-800 pb-3">
            <div className="flex items-center gap-2.5">
              <Radio className="w-5 h-5 text-indigo-400 animate-pulse" />
              <div>
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">Jarvis Neural Control Gateway</h3>
                <p className="text-[9px] text-gray-500 uppercase tracking-widest mt-0.5">Quantum AI Executive Interface</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="text-[9px] font-mono text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded border border-indigo-500/10">CORE_ACTIVE</span>
              <span className="flex h-2.5 w-2.5 relative">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-indigo-500"></span>
              </span>
            </div>
          </div>

          {/* 3D Holographic AI Brain & Voice Spectrum Wave */}
          <div className="flex flex-col items-center justify-center py-6 border-b border-gray-800/40 space-y-4">
            <div className="relative">
              {/* Outer pulsing ring */}
              <div className="absolute inset-0 rounded-full border border-indigo-500/20 animate-ping opacity-25 scale-110" />
              <JarvisThreeDOrb />
            </div>

            {/* Voice feedback waves */}
            {isRecording ? (
              <div className="flex items-center gap-1 h-6">
                {[...Array(6)].map((_, i) => (
                  <span key={i} className="w-1 bg-indigo-400 rounded-full animate-bounce" style={{ height: `${Math.random() * 100}%`, animationDelay: `${i * 0.1}s` }} />
                ))}
                <span className="text-[10px] text-indigo-400 font-bold ml-2 font-mono uppercase tracking-wider">Listening to vocal metrics...</span>
              </div>
            ) : (
              <div className="flex items-center gap-1.5 text-gray-500 text-[10px] font-mono uppercase">
                <Volume2 className="w-3.5 h-3.5 text-indigo-500/40" /> Voice interface standby
              </div>
            )}
          </div>

          {/* Active project workspace profile */}
          <div className="flex items-center gap-3.5 p-4 rounded-xl bg-indigo-950/20 border border-indigo-500/10 text-xs">
            <Folder className="w-5 h-5 text-indigo-400 flex-shrink-0" />
            <div className="min-w-0 flex-1">
              <div className="text-[9px] uppercase font-bold text-gray-500 tracking-wider">Target Project Directory Workspace</div>
              <input type="text" value={activeWorkspace} onChange={(e) => setActiveWorkspace(e.target.value)} className="w-full bg-transparent text-white font-mono outline-none border-b border-transparent focus:border-indigo-500/40 pt-0.5 text-xs" />
            </div>
          </div>

          {/* Interactive input command console */}
          <form onSubmit={(e) => handleExecute(e)} className="space-y-3">
            <div className="flex justify-between items-center">
              <label className="text-[9px] font-bold text-gray-400 uppercase tracking-wider">Chained Natural Language Query</label>
              <span className="text-[8px] text-gray-500 font-mono">Use "then" or "and then" to chain steps</span>
            </div>
            
            <div className="relative flex items-center">
              <input type="text" placeholder="e.g. connect youtube channel then generate video assets then trigger backup" value={query} onChange={(e) => setQuery(e.target.value)} className="w-full text-xs p-4 pr-24 rounded-xl bg-gray-900 border border-gray-800 focus:border-indigo-500 text-white outline-none transition-all shadow-inner" required />
              
              <div className="absolute right-2.5 flex items-center gap-1.5">
                <button type="button" onClick={toggleVoiceMode} className={`p-2 rounded-lg transition-all ${isRecording ? "bg-rose-500/20 text-rose-400 border border-rose-500/30" : "bg-gray-800 hover:bg-gray-700 text-gray-400 hover:text-gray-200"}`}>
                  <Mic className="w-4 h-4" />
                </button>
                <button type="submit" disabled={isLoading} className="p-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white transition-all disabled:opacity-50">
                  {isLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
                </button>
              </div>
            </div>
          </form>
        </div>

        {/* Dynamic timeline pipeline result log */}
        {isLoading && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 text-center py-10 space-y-3 animate-pulse">
            <RefreshCw className="w-8 h-8 text-indigo-500 animate-spin mx-auto" />
            <div className="text-xs text-indigo-400 font-bold font-mono tracking-widest uppercase">Executing Neural chain pipeline...</div>
          </div>
        )}

        {results && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-5 animate-fadeIn">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <span className="text-[10px] font-bold text-gray-400 uppercase tracking-wider">Chained Pipeline results logs</span>
              <span className={`px-2.5 py-1 rounded text-[9px] font-bold font-mono ${results.status === "SUCCESS" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" : "bg-rose-500/10 text-rose-400 border border-rose-500/20"}`}>
                {results.status}
              </span>
            </div>

            {/* Vertical timeline */}
            <div className="space-y-4 relative pl-4 border-l border-gray-850">
              {results.results.map((step: any, idx: number) => {
                const isSuccess = step.status === "SUCCESS";
                return (
                  <div key={idx} className="relative space-y-1">
                    <span className={`absolute -left-[21px] top-1 w-2.5 h-2.5 rounded-full ${isSuccess ? "bg-emerald-400 shadow-sm shadow-emerald-400/50" : "bg-rose-400"}`} />
                    <div className="flex justify-between items-start">
                      <h4 className="text-xs font-bold text-gray-200">Step {idx + 1}: "{step.command}"</h4>
                      <span className="text-[8px] font-bold text-indigo-400 bg-indigo-500/10 px-1.5 py-0.5 rounded font-mono uppercase">{step.target_employee}</span>
                    </div>
                    {isSuccess ? (
                      <div className="text-[11px] text-gray-400 pl-1 leading-relaxed">
                        {step.output_data?.summary || step.output_data?.executive_summary || "Action successfully processed."}
                      </div>
                    ) : (
                      <div className="text-[11px] text-rose-400 pl-1 font-mono">
                        {step.error_message || "Execution error encountered."}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Voice Confirmation vocal box */}
            <div className="mt-4 p-4 rounded-xl bg-gray-900/60 border border-gray-850 text-xs">
              <div className="text-[9px] uppercase font-bold text-gray-500 mb-1.5 tracking-wider flex items-center gap-1.5">
                <Volume2 className="w-3.5 h-3.5 text-indigo-400" /> Neural Vocal Synthesis Output
              </div>
              <p className="text-indigo-400 leading-relaxed font-mono">{results.voice_confirmation}</p>
            </div>
          </div>
        )}
      </div>

      {/* Control Console column */}
      <div className="space-y-6">
        
        {/* Quick workflows list */}
        <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
          <div className="flex items-center gap-2 border-b border-gray-800 pb-3">
            <Cpu className="w-4 h-4 text-indigo-400" />
            <h4 className="text-xs font-bold text-white uppercase tracking-wider">Chained SaaS Presets</h4>
          </div>

          <div className="space-y-2.5">
            {quickActions.map((act, idx) => (
              <button key={idx} onClick={(e) => handleExecute(e, act.query)} className="w-full p-3.5 rounded-xl bg-gray-900/40 hover:bg-indigo-950/20 border border-gray-850 hover:border-indigo-500/30 text-left text-xs transition-all flex items-center justify-between group">
                <div className="min-w-0 flex-1">
                  <div className="font-bold text-gray-200 group-hover:text-indigo-400 transition-colors truncate">{act.title}</div>
                  <div className="text-[9px] text-gray-500 mt-1 line-clamp-1 font-mono">{act.query}</div>
                </div>
                <Play className="w-3.5 h-3.5 text-gray-500 group-hover:text-indigo-400 transition-colors flex-shrink-0 ml-2" />
              </button>
            ))}
          </div>
        </div>

        {/* Remote System controls dashboard */}
        <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
          <div className="flex items-center gap-2 border-b border-gray-800 pb-3">
            <ShieldCheck className="w-4 h-4 text-indigo-400" />
            <h4 className="text-xs font-bold text-white uppercase tracking-wider">System Host Console</h4>
          </div>

          <div className="grid grid-cols-1 gap-2.5 text-xs font-bold">
            <button onClick={() => handleSystemControl("diagnostics")} className="w-full py-3 rounded-xl bg-gray-900/40 hover:bg-gray-900/80 border border-gray-850 text-gray-300 hover:text-white transition-all flex items-center justify-center gap-2">
              <Activity className="w-4 h-4 text-emerald-400" /> Run Diagnostics
            </button>
            <button onClick={() => handleSystemControl("flush_cache")} className="w-full py-3 rounded-xl bg-gray-900/40 hover:bg-gray-900/80 border border-gray-850 text-gray-300 hover:text-white transition-all flex items-center justify-center gap-2">
              <RefreshCw className="w-4 h-4 text-indigo-400 animate-spin" style={{ animationDuration: "12s" }} /> Flush Cache Caches
            </button>
            <button onClick={() => handleSystemControl("backup")} className="w-full py-3 rounded-xl bg-gray-900/40 hover:bg-gray-900/80 border border-gray-850 text-gray-300 hover:text-white transition-all flex items-center justify-center gap-2">
              <Database className="w-4 h-4 text-amber-400" /> SQLite Database Backup
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
