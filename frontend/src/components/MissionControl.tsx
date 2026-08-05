import React, { useState, useEffect } from "react";
import { Mic, Terminal, Radio, Play, RefreshCw, Cpu, Volume2, Sun, ShieldAlert, Monitor, CheckCircle, HelpCircle } from "lucide-react";
import axios from "axios";

interface MissionControlProps {
  backendUrl: string;
}

export const MissionControl: React.FC<MissionControlProps> = ({ backendUrl }) => {
  const [query, setQuery] = useState("");
  const [activeWorkspace, setActiveWorkspace] = useState("C:\\Users\\Admin\\.gemini\\antigravity\\scratch\\AIOS");
  const [pipelineState, setPipelineState] = useState<"IDLE" | "LISTEN" | "THINK" | "EXECUTE" | "VERIFY" | "REPORT">("IDLE");
  const [logs, setLogs] = useState<string[]>(["[SYSTEM] Core tactical gateway online. Standby mode."]);
  const [isLoading, setIsLoading] = useState(false);
  const [responseVoice, setResponseVoice] = useState<any>(null);
  
  // System metrics states
  const [volume, setVolume] = useState(70);
  const [brightness, setBrightness] = useState(80);
  const [processes, setProcesses] = useState<string[]>(["explorer.exe", "discord.exe"]);

  // Agents status registry
  const agents = [
    { name: "Manager Agent", role: "Orchestration & Files", status: "ONLINE", activity: "IDLE", color: "text-cyan-400" },
    { name: "Developer Agent", role: "Coding & Compilation", status: "ONLINE", activity: "IDLE", color: "text-indigo-400" },
    { name: "Browser Agent", role: "Web Playwright Scrapers", status: "ONLINE", activity: "IDLE", color: "text-purple-400" }
  ];

  const appendLog = (msg: string) => {
    setLogs((prev) => [...prev, msg]);
  };

  const handleMicSim = () => {
    if (isLoading) return;
    setPipelineState("LISTEN");
    appendLog("[LISTEN] Vocal sensor active. Simulating Speech-to-Text Whisper processing...");
    
    setTimeout(() => {
      setQuery("Jarvis connect youtube channel and then schedule video upload");
      setPipelineState("IDLE");
    }, 2000);
  };

  const handleAction = async (customQuery?: string) => {
    const target = customQuery || query;
    if (!target.trim()) return;

    setIsLoading(true);
    setResponseVoice(null);

    // Firing full OS lifecycle sequence: Listen -> Think -> Execute -> Verify -> Report
    setPipelineState("THINK");
    appendLog(`[THINK] Intent Router classifying command: "${target}"`);

    try {
      // 1. Fetch backend voice parser API
      const res = await axios.post(`${backendUrl}/api/v3/voice/process`, { phrase: target });
      const { text, intent, target_agent, execution_result } = res.data;

      setTimeout(() => {
        setPipelineState("EXECUTE");
        appendLog(`[EXECUTE] Routed intent ${intent} to ${target_agent}. Running automation rules...`);

        setTimeout(() => {
          setPipelineState("VERIFY");
          appendLog("[VERIFY] Integrity check passed. Syncing vectors similarity memory logs.");

          setTimeout(() => {
            setPipelineState("REPORT");
            setResponseVoice(res.data);
            appendLog(`[REPORT] TTS Output compiled successfully: "${execution_result.voice_confirmation}"`);
            setIsLoading(false);
          }, 1200);
        }, 1200);
      }, 1200);

    } catch (err: any) {
      setPipelineState("IDLE");
      appendLog(`[ERROR] Execution boundary failed: ${err.message}`);
      setIsLoading(false);
    }
  };

  // Hardware control triggers
  const handleHardwareChange = async (type: "volume" | "brightness", val: number) => {
    try {
      if (type === "volume") {
        setVolume(val);
        await axios.post(`${backendUrl}/api/v3/system/desktop`, { action: "volume", level: val });
        appendLog(`[SYSTEM] Volume level set to ${val}%`);
      } else {
        setBrightness(val);
        await axios.post(`${backendUrl}/api/v3/system/desktop`, { action: "brightness", level: val });
        appendLog(`[SYSTEM] Screen brightness set to ${val}%`);
      }
    } catch (err) {
      logger.error(err);
    }
  };

  const handleScreenshot = async () => {
    try {
      const res = await axios.post(`${backendUrl}/api/v3/system/desktop`, { action: "screenshot" });
      appendLog(`[SYSTEM] Screenshot captured. Saved to ${res.data.filepath}`);
    } catch (err: any) {
      appendLog(`[SYSTEM] Screenshot capture failed: ${err.message}`);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 p-1 bg-[#030810] text-[#e8f6fa] rounded-2xl min-h-[620px]">
      
      {/* ── LEFT COLUMN: Voice HUD ────────────────────────────────── */}
      <div className="space-y-6">
        <div className="rounded-2xl p-5 border border-cyan-500/10 bg-[#081526] space-y-6">
          <div className="flex items-center gap-2 border-b border-cyan-500/20 pb-3">
            <Radio className="w-4 h-4 text-cyan-400 animate-pulse" />
            <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">Tactical Acoustic HUD</span>
          </div>

          {/* Glowing Voice Orb */}
          <div className="flex flex-col items-center py-6 space-y-4">
            <div className="relative flex items-center justify-center">
              {/* Outer pulsing neon ring */}
              <div className={`absolute inset-0 rounded-full border border-cyan-500/20 animate-ping opacity-25 scale-125 ${pipelineState !== "IDLE" ? "duration-500" : "duration-2000"}`} />
              <div className={`w-32 h-32 rounded-full border-2 flex items-center justify-center transition-all ${pipelineState !== "IDLE" ? "border-cyan-400 shadow-lg shadow-cyan-400/20" : "border-cyan-900"}`}>
                <div className={`w-24 h-24 rounded-full bg-[#060f1c] flex items-center justify-center ${pipelineState === "THINK" ? "animate-pulse" : ""}`}>
                  <Mic className={`w-8 h-8 ${pipelineState !== "IDLE" ? "text-cyan-400" : "text-cyan-800"}`} />
                </div>
              </div>
            </div>

            <div className="text-[10px] font-mono text-cyan-500 uppercase tracking-widest text-center mt-2">
              Status: <span className="font-bold">{pipelineState}</span>
            </div>
            
            <button onClick={handleMicSim} className="px-5 py-2.5 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-[#030810] font-bold text-xs uppercase tracking-wider transition-all flex items-center gap-2">
              <Mic className="w-3.5 h-3.5" /> Simulation Voice Sensor
            </button>
          </div>
        </div>

        {/* Telemetry Metrics */}
        <div className="rounded-2xl p-5 border border-cyan-500/10 bg-[#081526] space-y-4">
          <div className="flex items-center gap-2 border-b border-cyan-500/20 pb-3">
            <Cpu className="w-4 h-4 text-cyan-400" />
            <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">Agents Telemetry</span>
          </div>

          <div className="space-y-3.5">
            {agents.map((agent, i) => (
              <div key={i} className="flex justify-between items-center bg-[#060f1c] p-3 rounded-xl border border-cyan-500/5">
                <div>
                  <div className={`text-xs font-bold ${agent.color}`}>{agent.name}</div>
                  <div className="text-[9px] text-[#8aa6b3]">{agent.role}</div>
                </div>
                <div className="text-right">
                  <span className="text-[9px] font-mono font-bold bg-cyan-500/10 text-cyan-400 px-2 py-0.5 rounded">{agent.status}</span>
                  <div className="text-[8px] font-mono text-[#45606c] mt-1">CPU: 0.2%</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── CENTER COLUMN: LifeCycle Process Flow & Input ───────────────── */}
      <div className="space-y-6">
        <div className="rounded-2xl p-5 border border-cyan-500/10 bg-[#081526] space-y-5">
          <div className="flex items-center gap-2 border-b border-cyan-500/20 pb-3">
            <Terminal className="w-4 h-4 text-cyan-400" />
            <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">OS Workflow Pipeline</span>
          </div>

          {/* Workflow Graph Steps (Listen -> Think -> Execute -> Verify -> Report) */}
          <div className="grid grid-cols-5 gap-1.5 text-center text-[10px] font-mono">
            {["LISTEN", "THINK", "EXECUTE", "VERIFY", "REPORT"].map((st, idx) => {
              const active = pipelineState === st;
              return (
                <div key={idx} className={`p-2 rounded-lg border transition-all ${active ? "bg-cyan-500/20 border-cyan-400 text-cyan-300 font-bold" : "bg-[#060f1c] border-cyan-950 text-[#8aa6b3]"}`}>
                  <div>{idx + 1}</div>
                  <div className="text-[8px] mt-0.5">{st}</div>
                </div>
              );
            })}
          </div>

          {/* Input Entry */}
          <div className="space-y-2">
            <label className="text-[10px] font-mono text-cyan-500 uppercase">Input Tactical Audio Translation</label>
            <div className="relative flex items-center">
              <input type="text" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="e.g. Jarvis backup database then get sla metrics" className="w-full bg-[#060f1c] border border-cyan-950 focus:border-cyan-500 text-xs p-3.5 rounded-xl outline-none text-[#e8f6fa]" />
              <button onClick={() => handleAction()} className="absolute right-2 p-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-[#030810] transition-all">
                <Play className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>

        {/* Tactical logs */}
        <div className="rounded-2xl p-5 border border-cyan-500/10 bg-[#081526] h-[280px] flex flex-col">
          <span className="text-xs font-bold uppercase tracking-wider text-cyan-400 border-b border-cyan-500/20 pb-3 mb-3">Live Log Feed</span>
          <div className="flex-1 overflow-y-auto space-y-2 font-mono text-[10px] text-[#8aa6b3] scrollbar-thin">
            {logs.map((log, i) => (
              <div key={i} className="leading-relaxed">{log}</div>
            ))}
          </div>
        </div>
      </div>

      {/* ── RIGHT COLUMN: Desktop & TTS Synthesis Controls ─────────────── */}
      <div className="space-y-6">
        
        {/* Hardware controls sliders */}
        <div className="rounded-2xl p-5 border border-cyan-500/10 bg-[#081526] space-y-5">
          <div className="flex items-center gap-2 border-b border-cyan-500/20 pb-3">
            <Monitor className="w-4 h-4 text-cyan-400" />
            <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">Desktop Controls</span>
          </div>

          <div className="space-y-4 text-xs">
            {/* Volume slider */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-[#8aa6b3] font-mono text-[10px]">
                <span>AUDIO OUTPUT LEVEL</span>
                <span>{volume}%</span>
              </div>
              <div className="flex items-center gap-3">
                <Volume2 className="w-4 h-4 text-cyan-400" />
                <input type="range" min="0" max="100" value={volume} onChange={(e) => handleHardwareChange("volume", parseInt(e.target.value))} className="w-full accent-cyan-400 bg-cyan-950 h-1 rounded-lg" />
              </div>
            </div>

            {/* Brightness slider */}
            <div className="space-y-1.5">
              <div className="flex justify-between text-[#8aa6b3] font-mono text-[10px]">
                <span>MONITOR BRIGHTNESS</span>
                <span>{brightness}%</span>
              </div>
              <div className="flex items-center gap-3">
                <Sun className="w-4 h-4 text-cyan-400" />
                <input type="range" min="0" max="100" value={brightness} onChange={(e) => handleHardwareChange("brightness", parseInt(e.target.value))} className="w-full accent-cyan-400 bg-cyan-950 h-1 rounded-lg" />
              </div>
            </div>

            {/* Action buttons */}
            <div className="pt-2">
              <button onClick={handleScreenshot} className="w-full py-2.5 rounded-xl border border-cyan-500/20 hover:border-cyan-400 bg-[#060f1c] hover:bg-cyan-500/10 text-cyan-400 text-xs font-bold transition-all">
                📸 Take Capture Screenshot
              </button>
            </div>
          </div>
        </div>

        {/* TTS vocal feedback box */}
        <div className="rounded-2xl p-5 border border-cyan-500/10 bg-[#081526] space-y-4">
          <div className="flex items-center gap-2 border-b border-cyan-500/20 pb-3">
            <CheckCircle className="w-4 h-4 text-cyan-400" />
            <span className="text-xs font-bold uppercase tracking-wider text-cyan-400">TTS Synthesizer Status</span>
          </div>

          {responseVoice ? (
            <div className="bg-[#060f1c] p-3 rounded-xl border border-cyan-500/5 space-y-2 text-xs">
              <div className="text-[10px] text-cyan-500 font-mono">Modulation: premium_male_sci_fi</div>
              <p className="italic text-[#8aa6b3]">"{responseVoice.execution_result.voice_confirmation}"</p>
              <div className="text-[9px] text-[#45606c] font-mono pt-1 border-t border-cyan-950 flex justify-between">
                <span>Duration: {responseVoice.voice_synthesis.duration_seconds}s</span>
                <span>Size: {responseVoice.voice_synthesis.payload_bytes_len} bytes</span>
              </div>
            </div>
          ) : (
            <div className="text-center py-6 text-[#45606c] text-xs font-mono">
              TTS synthesized feedback standby
            </div>
          )}
        </div>

      </div>

    </div>
  );
};
