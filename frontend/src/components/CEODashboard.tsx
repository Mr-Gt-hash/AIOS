import React, { useState, useEffect } from "react";
import { Activity, BarChart3, TrendingUp, AlertTriangle, ShieldCheck } from "lucide-react";
import axios from "axios";

interface CEODashboardProps {
  backendUrl: string;
}

export const CEODashboard: React.FC<CEODashboardProps> = ({ backendUrl }) => {
  const [metrics, setMetrics] = useState({
    system_health: 100,
    active_employees: 12,
    total_calls: 0,
    average_latency: 0,
    estimated_cost: 0.0,
    providers: [] as string[]
  });
  const [logs, setLogs] = useState<any[]>([]);

  useEffect(() => {
    // Poll system metrics and health APIs
    const fetchData = async () => {
      try {
        const metricsRes = await axios.get(`${backendUrl}/api/v2/system/metrics`);
        const healthRes = await axios.get(`${backendUrl}/api/v2/health`);
        const provRes = await axios.get(`${backendUrl}/api/v2/gateway/health`);
        
        setMetrics({
          system_health: healthRes.data.status === "operational" ? 100 : 80,
          active_employees: healthRes.data.agents_active || 12,
          total_calls: metricsRes.data.total_calls || 0,
          average_latency: metricsRes.data.average_latency || 0,
          estimated_cost: metricsRes.data.estimated_cost || 0.0,
          providers: provRes.data.providers || []
        });

        const logsRes = await axios.get(`${backendUrl}/api/v2/system/logs`);
        setLogs(logsRes.data.logs || []);
      } catch (err) {
        console.warn("Failed to fetch dashboard metrics:", err);
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [backendUrl]);

  return (
    <div className="space-y-6">
      {/* Metrics Row */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
        <div className="glass-card rounded-2xl p-5 border border-gray-800 flex items-center justify-between">
          <div>
            <div className="text-xs text-gray-400 font-semibold mb-1 uppercase tracking-wider">System Health</div>
            <div className="text-2xl font-extrabold text-emerald-400">{metrics.system_health}%</div>
          </div>
          <ShieldCheck className="w-8 h-8 text-emerald-400 opacity-80" />
        </div>

        <div className="glass-card rounded-2xl p-5 border border-gray-800 flex items-center justify-between">
          <div>
            <div className="text-xs text-gray-400 font-semibold mb-1 uppercase tracking-wider">Active Employees</div>
            <div className="text-2xl font-extrabold text-indigo-400">{metrics.active_employees} / 12</div>
          </div>
          <Activity className="w-8 h-8 text-indigo-400 opacity-80" />
        </div>

        <div className="glass-card rounded-2xl p-5 border border-gray-800 flex items-center justify-between">
          <div>
            <div className="text-xs text-gray-400 font-semibold mb-1 uppercase tracking-wider">Total Calls</div>
            <div className="text-2xl font-extrabold text-white">{metrics.total_calls}</div>
          </div>
          <BarChart3 className="w-8 h-8 text-indigo-400 opacity-80" />
        </div>

        <div className="glass-card rounded-2xl p-5 border border-gray-800 flex items-center justify-between">
          <div>
            <div className="text-xs text-gray-400 font-semibold mb-1 uppercase tracking-wider">Estimated Cost</div>
            <div className="text-2xl font-extrabold text-amber-400">${metrics.estimated_cost.toFixed(4)}</div>
          </div>
          <TrendingUp className="w-8 h-8 text-amber-400 opacity-80" />
        </div>
      </div>

      {/* Gateway Providers */}
      <div className="glass-card rounded-2xl p-6 border border-gray-800">
        <h3 className="text-sm font-semibold uppercase text-gray-400 mb-3 tracking-wider">Registered LLM Providers</h3>
        <div className="flex flex-wrap gap-3">
          {metrics.providers.map((prov) => (
            <span key={prov} className="px-3.5 py-1.5 rounded-full text-xs font-bold bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
              {prov.toUpperCase()} - Nominal
            </span>
          ))}
        </div>
      </div>

      {/* Centralized Monitoring Log Stream */}
      <div className="glass-card rounded-2xl p-6 border border-gray-800">
        <div className="flex items-center gap-2 mb-4">
          <AlertTriangle className="w-5 h-5 text-indigo-400" />
          <h3 className="text-base font-bold text-white">Centralized System Monitoring Log Stream</h3>
        </div>

        <div className="space-y-2.5 max-h-80 overflow-y-auto">
          {logs.length === 0 ? (
            <div className="text-center py-6 text-xs text-gray-500 font-medium">No log events recorded.</div>
          ) : (
            logs.map((log, idx) => (
              <div key={idx} className="p-3 rounded-lg bg-gray-900/40 border border-gray-800/60 text-xs flex justify-between items-center">
                <div className="flex items-center gap-3">
                  <span className="font-bold text-amber-400">[{log.level}]</span>
                  <span className="text-gray-300 font-medium">{log.message}</span>
                </div>
                <span className="text-gray-500 font-mono text-[10px]">{log.timestamp}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
