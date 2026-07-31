import React from "react";
import { PhoneCall, Play, Server, RefreshCw, Database } from "lucide-react";
import axios from "axios";

interface MobileCompanionProps {
  backendUrl: string;
}

export const MobileCompanion: React.FC<MobileCompanionProps> = ({ backendUrl }) => {
  const triggerBriefing = async () => {
    try {
      await axios.post(`${backendUrl}/api/v2/ceo/briefing`);
      alert("Daily Briefing triggered successfully.");
    } catch (err) {
      alert("Failed to trigger briefing.");
    }
  };

  const triggerHealth = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/health`);
      alert(`System Status: ${res.data.status}`);
    } catch (err) {
      alert("Server unreachable.");
    }
  };

  const triggerBackup = async () => {
    try {
      await axios.post(`${backendUrl}/api/v2/integrations/aws/backup`, { filepath: "auth.db" });
      alert("S3 Database Backup simulated successfully.");
    } catch (err) {
      alert("Failed to execute S3 backup.");
    }
  };

  return (
    <div className="glass-card rounded-2xl p-5 border border-gray-800 space-y-4">
      <div className="flex items-center gap-2 border-b border-gray-800 pb-3">
        <PhoneCall className="w-4 h-4 text-indigo-400" />
        <h4 className="text-xs font-bold text-white uppercase tracking-wider">Jarvis Mobile Companion</h4>
      </div>

      <div className="grid grid-cols-2 gap-3 text-xs">
        <button onClick={triggerBriefing} className="p-3 rounded-xl bg-indigo-600/10 border border-indigo-500/20 hover:bg-indigo-600 text-indigo-400 hover:text-white transition-all font-bold flex flex-col items-center gap-2 text-center">
          <Play className="w-5 h-5" /> Trigger Briefing
        </button>
        
        <button onClick={triggerHealth} className="p-3 rounded-xl bg-emerald-600/10 border border-emerald-500/20 hover:bg-emerald-600 text-emerald-400 hover:text-white transition-all font-bold flex flex-col items-center gap-2 text-center">
          <Server className="w-5 h-5" /> Diagnostics
        </button>

        <button onClick={triggerBackup} className="p-3 rounded-xl bg-amber-600/10 border border-amber-500/20 hover:bg-amber-600 text-amber-400 hover:text-white transition-all font-bold flex flex-col items-center gap-2 text-center col-span-2">
          <Database className="w-5 h-5" /> Trigger S3 Backup
        </button>
      </div>
    </div>
  );
};
