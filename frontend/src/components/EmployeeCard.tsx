"use client";

import React, { useState } from "react";
import { Play, Activity, CheckCircle, ShieldAlert, Cpu } from "lucide-react";
import axios from "axios";

export interface EmployeeInfo {
  employee_id: string;
  name: string;
  purpose: string;
  responsibilities: string[];
}

interface EmployeeCardProps {
  employee: EmployeeInfo;
  onTaskCompleted?: (result: any) => void;
}

export const EmployeeCard: React.FC<EmployeeCardProps> = ({
  employee,
  onTaskCompleted,
}) => {
  const [isRunning, setIsRunning] = useState(false);
  const [lastResult, setLastResult] = useState<any>(null);

  const handleExecute = async () => {
    setIsRunning(true);
    try {
      const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const response = await axios.post(
        `${backendUrl}/api/v1/employees/${employee.employee_id}/execute`,
        {
          task_id: `dash-${Date.now()}`,
          action: `Dashboard Direct Trigger for ${employee.name}`,
          parameters: { manual_trigger: true },
        }
      );
      setLastResult(response.data);
      if (onTaskCompleted) onTaskCompleted(response.data);
    } catch (err: any) {
      console.error(`Failed executing ${employee.name}`, err);
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="glass-card glass-card-hover rounded-2xl p-5 border border-gray-800 flex flex-col justify-between relative overflow-hidden group">
      <div className="absolute top-0 right-0 w-32 h-32 bg-indigo-600/5 rounded-full blur-2xl group-hover:bg-indigo-600/10 transition-all pointer-events-none" />

      <div>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2.5">
            <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <span className="text-[10px] font-bold text-indigo-400 tracking-widest uppercase">
                {employee.employee_id}
              </span>
              <h4 className="text-base font-bold text-white leading-tight">
                {employee.name}
              </h4>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" /> Active
          </span>
        </div>

        <p className="text-xs text-gray-300 mb-4 line-clamp-2 leading-relaxed">
          {employee.purpose}
        </p>

        <div className="space-y-1.5 mb-4">
          {employee.responsibilities.slice(0, 2).map((resp, i) => (
            <div key={i} className="flex items-center gap-2 text-xs text-gray-400">
              <CheckCircle className="w-3.5 h-3.5 text-indigo-400 shrink-0" />
              <span className="truncate">{resp}</span>
            </div>
          ))}
        </div>
      </div>

      <div>
        {lastResult && (
          <div className="mb-3 p-2.5 rounded-xl bg-gray-900/80 border border-gray-800 text-[11px]">
            <div className="flex items-center justify-between text-gray-400 mb-1">
              <span>Status: <strong className="text-emerald-400">{lastResult.status}</strong></span>
              <span>Tokens: {lastResult.tokens_used}</span>
            </div>
            {lastResult.kpis && lastResult.kpis.length > 0 && (
              <div className="text-indigo-300 font-medium">
                KPI: {lastResult.kpis[0].name} = {lastResult.kpis[0].value}{lastResult.kpis[0].unit}
              </div>
            )}
          </div>
        )}

        <button
          onClick={handleExecute}
          disabled={isRunning}
          className="w-full py-2.5 rounded-xl text-xs font-semibold text-white bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 transition shadow-lg shadow-indigo-600/20 flex items-center justify-center gap-2"
        >
          {isRunning ? (
            <>
              <Activity className="w-4 h-4 animate-spin" /> Executing Task...
            </>
          ) : (
            <>
              <Play className="w-3.5 h-3.5 fill-current" /> Execute Operation
            </>
          )}
        </button>
      </div>
    </div>
  );
};
