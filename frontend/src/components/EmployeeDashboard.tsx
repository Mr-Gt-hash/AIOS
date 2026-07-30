import React, { useState, useEffect } from "react";
import { Play, ToggleLeft, ToggleRight, Sparkles } from "lucide-react";
import axios from "axios";

interface EmployeeInfo {
  employee_id: string;
  employee_name: string;
  department: string;
  specialization: string;
  kpi_targets: Record<string, number>;
}

interface EmployeeDashboardProps {
  backendUrl: string;
}

export const EmployeeDashboard: React.FC<EmployeeDashboardProps> = ({ backendUrl }) => {
  const [employees, setEmployees] = useState<EmployeeInfo[]>([]);
  const [disabledMap, setDisabledMap] = useState<Record<string, boolean>>({});
  
  // Manual Assignment Form States
  const [selectedAgent, setSelectedAgent] = useState("");
  const [action, setAction] = useState("");
  const [parameters, setParameters] = useState("");
  const [execResult, setExecResult] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(false);

  const fetchEmployees = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/agents`);
      setEmployees(res.data.agents || []);
      
      // Auto-populate target agent dropdown
      if (res.data.agents && res.data.agents.length > 0 && !selectedAgent) {
        setSelectedAgent(res.data.agents[0].employee_id);
      }
    } catch (err) {
      console.warn("Failed to fetch employees roster:", err);
    }
  };

  useEffect(() => {
    fetchEmployees();
  }, [backendUrl]);

  const toggleAgentState = async (employee_id: string) => {
    try {
      const res = await axios.post(`${backendUrl}/api/v2/agents/${employee_id}/toggle`);
      setDisabledMap(prev => ({
        ...prev,
        [employee_id]: res.data.disabled
      }));
    } catch (err) {
      console.error("Failed to toggle agent state:", err);
    }
  };

  const handleManualAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAgent || !action) return;

    setIsLoading(true);
    setExecResult(null);

    let parsedParams = {};
    try {
      if (parameters.trim()) {
        parsedParams = JSON.parse(parameters);
      }
    } catch (err) {
      alert("Invalid JSON parameters format.");
      setIsLoading(false);
      return;
    }

    try {
      const res = await axios.post(`${backendUrl}/api/v2/agents/${selectedAgent}/execute`, {
        action: action,
        parameters: parsedParams
      });
      setExecResult(res.data);
    } catch (err: any) {
      setExecResult({
        status: "FAILED",
        error_message: err.response?.data?.detail || err.message
      });
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Roster & Enable/Disable Toggle Column */}
      <div className="lg:col-span-2 space-y-4">
        <h3 className="text-base font-bold text-white mb-2">Autonomous AI Roster Management</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {employees.map((emp) => {
            const isDisabled = disabledMap[emp.employee_id] || false;
            return (
              <div key={emp.employee_id} className={`glass-card rounded-xl p-5 border border-gray-800 flex flex-col justify-between transition-opacity ${isDisabled ? "opacity-50" : ""}`}>
                <div>
                  <div className="flex justify-between items-start mb-2">
                    <h4 className="text-sm font-bold text-white">{emp.employee_name}</h4>
                    <button onClick={() => toggleAgentState(emp.employee_id)} className="text-gray-400 hover:text-white transition-colors">
                      {isDisabled ? (
                        <ToggleLeft className="w-8 h-8 text-gray-600" />
                      ) : (
                        <ToggleRight className="w-8 h-8 text-indigo-400" />
                      )}
                    </button>
                  </div>
                  <div className="text-[10px] uppercase font-bold text-indigo-400 mb-2">{emp.department}</div>
                  <p className="text-xs text-gray-400 mb-3">{emp.specialization}</p>
                </div>
                
                {/* KPIs Target display */}
                <div className="border-t border-gray-800 pt-3">
                  <div className="text-[10px] text-gray-500 font-bold mb-1 uppercase tracking-wider">KPI Targets</div>
                  <div className="flex gap-4">
                    {Object.entries(emp.kpi_targets || {}).slice(0, 2).map(([key, val]) => (
                      <div key={key}>
                        <div className="text-[10px] font-mono text-emerald-400">{val}%</div>
                        <div className="text-[8px] text-gray-500 uppercase">{key.replace("_", " ")}</div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Manual Task Assignment Panel Column */}
      <div className="space-y-4">
        <div className="glass-card rounded-2xl p-6 border border-gray-800">
          <div className="flex items-center gap-2 mb-4">
            <Sparkles className="w-5 h-5 text-indigo-400" />
            <h3 className="text-sm font-bold text-white">Manual Task Assignment</h3>
          </div>

          <form onSubmit={handleManualAssign} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-400 mb-1.5">Select Target Employee</label>
              <select value={selectedAgent} onChange={(e) => setSelectedAgent(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                {employees.map((emp) => (
                  <option key={emp.employee_id} value={emp.employee_id}>{emp.employee_name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-400 mb-1.5">Action Method</label>
              <input type="text" placeholder="e.g. generate_topics" value={action} onChange={(e) => setAction(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
            </div>

            <div>
              <label className="block text-xs font-semibold text-gray-400 mb-1.5">Parameters (JSON format)</label>
              <textarea placeholder='e.g. { "niche": "coding" }' value={parameters} onChange={(e) => setParameters(e.target.value)} rows={3} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white font-mono outline-none focus:border-indigo-500" />
            </div>

            <button type="submit" disabled={isLoading} className="w-full py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-800 text-white text-xs font-bold transition-colors flex items-center justify-center gap-2">
              <Play className="w-3.5 h-3.5" /> {isLoading ? "Executing..." : "Dispatch Task"}
            </button>
          </form>

          {/* Results display */}
          {execResult && (
            <div className="mt-5 border-t border-gray-800 pt-4">
              <div className="text-[10px] text-gray-500 font-bold mb-1.5 uppercase">Execution Output</div>
              <div className={`p-3 rounded-lg text-xs font-mono max-h-48 overflow-y-auto ${execResult.status === "SUCCESS" ? "bg-emerald-500/10 text-emerald-300" : "bg-red-500/10 text-red-300"}`}>
                <pre className="whitespace-pre-wrap">{JSON.stringify(execResult, null, 2)}</pre>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
