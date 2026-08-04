import React, { useState, useEffect } from "react";
import { Play, RotateCw, Settings, Layers, Key, Plus, Trash2, CheckCircle, ShieldAlert, Cpu, Workflow, Eye, Terminal } from "lucide-react";
import axios from "axios";

interface WorkflowDashboardV2Props {
  backendUrl: string;
}

export const WorkflowDashboardV2: React.FC<WorkflowDashboardV2Props> = ({ backendUrl }) => {
  const [activeSubTab, setActiveSubTab] = useState<"builder" | "templates" | "history" | "keys">("builder");
  const [authToken, setAuthToken] = useState("");

  // Data states
  const [workspaces, setWorkspaces] = useState<any[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState("");

  const [workflows, setWorkflows] = useState<any[]>([]);
  const [selectedWorkflowId, setSelectedWorkflowId] = useState("");
  const [runHistory, setRunHistory] = useState<any[]>([]);
  const [activeRunLogs, setActiveRunLogs] = useState<any[]>([]);

  // Node Visual Builder state
  const [workflowName, setWorkflowName] = useState("");
  const [nodes, setNodes] = useState<any[]>([
    { id: "node-1", type: "trigger", name: "Webhook Trigger", parameters: { default_payload: { status: "success" } } }
  ]);
  const [edges, setEdges] = useState<any[]>([]);

  // API Credentials state
  const [apiKeyForm, setApiKeyForm] = useState({ provider: "openai", value: "" });
  const [keyVerification, setKeyVerification] = useState<Record<string, boolean>>({});

  useEffect(() => {
    const token = localStorage.getItem("token") || "";
    setAuthToken(token);
  }, []);

  const getHeaders = () => ({
    headers: { Authorization: `Bearer ${authToken}` }
  });

  useEffect(() => {
    if (!authToken) return;
    loadWorkspaces();
  }, [authToken]);

  useEffect(() => {
    if (selectedWorkspaceId) {
      loadWorkflows();
    }
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (selectedWorkflowId) {
      loadRuns(selectedWorkflowId);
    }
  }, [selectedWorkflowId]);

  // Load functions
  const loadWorkspaces = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workspaces`, getHeaders());
      setWorkspaces(res.data.workspaces);
      if (res.data.workspaces.length > 0) {
        setSelectedWorkspaceId(res.data.workspaces[0].workspace_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadWorkflows = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workflows?workspace_id=${selectedWorkspaceId}`, getHeaders());
      setWorkflows(res.data.workflows);
      if (res.data.workflows.length > 0 && !selectedWorkflowId) {
        setSelectedWorkflowId(res.data.workflows[0].workflow_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadRuns = async (wfId: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workflows/${wfId}/runs`, getHeaders());
      setRunHistory(res.data.runs);
      if (res.data.runs.length > 0) {
        setActiveRunLogs(res.data.runs[0].logs);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const verifyKeyPresence = async (provider: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workflows/keys/${provider}`, getHeaders());
      setKeyVerification(prev => ({ ...prev, [provider]: res.data.has_key }));
    } catch (err) {
      console.error(err);
    }
  };

  // Actions
  const handleSaveWorkflow = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!workflowName.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/workflows`, {
        name: workflowName,
        workspace_id: selectedWorkspaceId,
        nodes,
        edges
      }, getHeaders());
      setWorkflowName("");
      setNodes([{ id: "node-1", type: "trigger", name: "Webhook Trigger", parameters: { default_payload: { status: "success" } } }]);
      setEdges([]);
      loadWorkflows();
      alert("Workflow blueprint successfully created!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleExecuteWorkflow = async (wfId: string) => {
    try {
      const res = await axios.post(`${backendUrl}/api/v2/workflows/${wfId}/execute`, {}, getHeaders());
      loadRuns(wfId);
      alert(`Workflow execution triggered! Status: ${res.data.run.status}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleDeleteWorkflow = async (wfId: string) => {
    if (!confirm("Decommission this workflow blueprint?")) return;
    try {
      await axios.delete(`${backendUrl}/api/v2/workflows/${wfId}`, getHeaders());
      loadWorkflows();
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleSaveKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!apiKeyForm.value.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/workflows/keys`, apiKeyForm, getHeaders());
      verifyKeyPresence(apiKeyForm.provider);
      setApiKeyForm(prev => ({ ...prev, value: "" }));
      alert(`Encrypted key for ${apiKeyForm.provider} successfully saved.`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const addNode = (type: string) => {
    const newId = `node-${nodes.length + 1}`;
    let name = "Node";
    let params: Record<string, any> = {};

    if (type === "ai_employee") {
      name = "AI Employee Task";
      params = { employee_id: "content_writer_ai", action: "write_blog_post", inputs: {} };
    } else if (type === "api_integration") {
      name = "Slack Notification";
      params = { provider: "slack", action: "post_message" };
    } else if (type === "conditional") {
      name = "Conditional Branch";
      params = { expression: "status == 'success'" };
    } else if (type === "approval") {
      name = "Human Approval Check";
      params = { description: "High risk publish action", risk_level: "HIGH" };
    }

    setNodes(prev => [...prev, { id: newId, type, name, parameters: params }]);
    
    // Auto-connect edge from previous node
    if (nodes.length > 0) {
      const prevId = nodes[nodes.length - 1].id;
      setEdges(prev => [...prev, { source: prevId, target: newId }]);
    }
  };

  const removeLastNode = () => {
    if (nodes.length <= 1) return;
    setNodes(prev => prev.slice(0, -1));
    setEdges(prev => prev.slice(0, -1));
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sub Tabs Panel */}
      <div className="lg:col-span-1 space-y-3">
        <div className="glass-card rounded-2xl p-4 border border-indigo-500/10 space-y-2">
          {/* Workspace selection */}
          <div className="mb-4">
            <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Workspace</label>
            <select value={selectedWorkspaceId} onChange={(e) => setSelectedWorkspaceId(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
              {workspaces.map((w) => (
                <option key={w.workspace_id} value={w.workspace_id}>{w.name}</option>
              ))}
            </select>
          </div>

          <button onClick={() => setActiveSubTab("builder")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "builder" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Workflow className="w-4 h-4" /> Visual Workflow Builder
          </button>
          <button onClick={() => setActiveSubTab("templates")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "templates" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Layers className="w-4 h-4" /> Workflow Blueprints
          </button>
          <button onClick={() => setActiveSubTab("history")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "history" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Terminal className="w-4 h-4" /> Execution Monitor
          </button>
          <button onClick={() => setActiveSubTab("keys")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "keys" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Key className="w-4 h-4" /> API Credentials
          </button>
        </div>
      </div>

      {/* Main Workflow Content Area */}
      <div className="lg:col-span-3 space-y-6">
        
        {/* Tab 1: Visual builder */}
        {activeSubTab === "builder" && (
          <div className="space-y-6">
            {/* Visual Nodes Builder Canvas */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
              <div className="flex justify-between items-center border-b border-gray-800 pb-3">
                <h3 className="text-xs font-bold text-white uppercase tracking-wider">Visual Workflow Canvas</h3>
                <div className="flex gap-2">
                  <button type="button" onClick={() => addNode("ai_employee")} className="px-2.5 py-1.5 rounded bg-gray-900 border border-gray-800 hover:border-indigo-500/20 text-gray-300 text-[10px] font-bold transition-all flex items-center gap-1"><Plus className="w-3 h-3 text-indigo-400" /> AI Employee</button>
                  <button type="button" onClick={() => addNode("api_integration")} className="px-2.5 py-1.5 rounded bg-gray-900 border border-gray-800 hover:border-indigo-500/20 text-gray-300 text-[10px] font-bold transition-all flex items-center gap-1"><Plus className="w-3 h-3 text-indigo-400" /> API Integration</button>
                  <button type="button" onClick={() => addNode("conditional")} className="px-2.5 py-1.5 rounded bg-gray-900 border border-gray-800 hover:border-indigo-500/20 text-gray-300 text-[10px] font-bold transition-all flex items-center gap-1"><Plus className="w-3 h-3 text-indigo-400" /> Conditional</button>
                  <button type="button" onClick={() => addNode("approval")} className="px-2.5 py-1.5 rounded bg-gray-900 border border-gray-800 hover:border-indigo-500/20 text-gray-300 text-[10px] font-bold transition-all flex items-center gap-1"><Plus className="w-3 h-3 text-indigo-400" /> Human Approval</button>
                  {nodes.length > 1 && (
                    <button type="button" onClick={removeLastNode} className="px-2.5 py-1.5 rounded bg-red-950/20 border border-red-500/20 text-red-400 text-[10px] font-bold transition-all">Remove Last</button>
                  )}
                </div>
              </div>

              {/* Dynamic visual graph list */}
              <div className="p-8 rounded-xl bg-gray-950 border border-gray-900 flex flex-col items-center gap-4 relative overflow-x-auto min-h-[220px] justify-center">
                {nodes.map((n, idx) => (
                  <React.Fragment key={n.id}>
                    <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/25 w-64 text-center shadow-lg shadow-indigo-500/5 relative">
                      <div className="text-[10px] uppercase font-mono font-bold text-indigo-400">{n.type}</div>
                      <div className="text-xs font-bold text-white mt-1">{n.name}</div>
                      <div className="text-[9px] text-gray-500 font-mono mt-1.5 line-clamp-1">{JSON.stringify(n.parameters)}</div>
                    </div>
                    {idx < nodes.length - 1 && (
                      <div className="w-0.5 h-6 bg-gradient-to-b from-indigo-500 to-indigo-700/60" />
                    )}
                  </React.Fragment>
                ))}
              </div>

              {/* Save form */}
              <form onSubmit={handleSaveWorkflow} className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-4 border-t border-gray-800">
                <div className="md:col-span-3">
                  <input type="text" placeholder="Workflow Blueprint Name (e.g. Outbound Campaign Dispatch)" value={workflowName} onChange={(e) => setWorkflowName(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                </div>
                <div>
                  <button type="submit" className="w-full p-3 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all flex items-center justify-center gap-1.5"><Play className="w-3.5 h-3.5" /> Save Blueprint</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Tab 2: Workflow blueprints templates */}
        {activeSubTab === "templates" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">Active Workflow Blueprints</h3>
            <div className="space-y-3">
              {workflows.map((wf) => (
                <div key={wf.workflow_id} className="p-4 rounded-xl bg-gray-900 border border-gray-850 flex items-center justify-between gap-4 hover:border-indigo-500/20 transition-all">
                  <div>
                    <h4 className="text-xs font-bold text-white flex items-center gap-2">
                      <Workflow className="w-3.5 h-3.5 text-indigo-400" /> {wf.name}
                    </h4>
                    <p className="text-[9px] text-gray-500 mt-1 font-mono">Blueprint ID: {wf.workflow_id} | {wf.nodes.length} Nodes configured</p>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => handleExecuteWorkflow(wf.workflow_id)} className="px-3.5 py-1.5 bg-indigo-600/10 hover:bg-indigo-600 border border-indigo-500/20 hover:text-white text-indigo-300 text-[10px] font-bold rounded-lg transition-all flex items-center gap-1"><Play className="w-3 h-3" /> Trigger Run</button>
                    <button onClick={() => handleDeleteWorkflow(wf.workflow_id)} className="p-1.5 bg-gray-850 hover:bg-red-500/10 border border-gray-800 text-red-400 rounded-lg transition-all"><Trash2 className="w-3.5 h-3.5" /></button>
                  </div>
                </div>
              ))}
              {workflows.length === 0 && (
                <div className="text-center text-xs text-gray-500 py-6">No workflow blueprints created. Design a flow in the visual builder deck.</div>
              )}
            </div>
          </div>
        )}

        {/* Tab 3: Execution history monitor logs */}
        {activeSubTab === "history" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Run logs selection card */}
            <div className="lg:col-span-1 glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-4">
              <div className="mb-4">
                <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Select Workflow</label>
                <select value={selectedWorkflowId} onChange={(e) => setSelectedWorkflowId(e.target.value)} className="w-full text-xs p-2 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                  {workflows.map((wf) => (
                    <option key={wf.workflow_id} value={wf.workflow_id}>{wf.name}</option>
                  ))}
                </select>
              </div>

              <h4 className="text-[10px] font-bold text-gray-400 uppercase border-b border-gray-800 pb-2">Execution Run Logs</h4>
              <div className="space-y-2 max-h-[300px] overflow-y-auto">
                {runHistory.map((run) => (
                  <button key={run.run_id} onClick={() => setActiveRunLogs(run.logs)} className="w-full text-left p-3 rounded-lg bg-gray-900 border border-gray-850 hover:border-indigo-500/25 transition-all block space-y-1">
                    <div className="flex justify-between items-center">
                      <span className="text-[10px] font-mono text-gray-400">{run.run_id}</span>
                      <span className={`text-[8px] font-bold px-1.5 py-0.5 rounded ${run.status === "SUCCESS" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/25" : run.status === "FAILED" ? "bg-red-500/10 text-red-400 border border-red-500/25" : "bg-indigo-500/10 text-indigo-400 border border-indigo-500/25"}`}>{run.status}</span>
                    </div>
                    <div className="text-[9px] text-gray-500">Triggered at {run.started_at.split("T")[0]}</div>
                  </button>
                ))}
                {runHistory.length === 0 && (
                  <div className="text-center text-xs text-gray-500 py-6">No historical runs.</div>
                )}
              </div>
            </div>

            {/* Steps log tracker card */}
            <div className="lg:col-span-2 glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3 flex items-center gap-2"><Terminal className="w-4 h-4 text-indigo-400" /> Sequential Steps Execution Logs</h3>
              <div className="space-y-3 font-mono text-[11px]">
                {activeRunLogs.map((log, idx) => (
                  <div key={idx} className="p-3 rounded-lg bg-gray-950 border border-gray-900 text-gray-300">
                    <div className="flex justify-between text-[9px] text-indigo-400/60 font-bold border-b border-gray-900 pb-1 mb-1.5">
                      <span>STEP: {log.step.toUpperCase()}</span>
                      <span>{log.timestamp.split("T")[1]?.slice(0, 8) || ""}</span>
                    </div>
                    <div className="text-gray-300">{log.message}</div>
                  </div>
                ))}
                {activeRunLogs.length === 0 && (
                  <div className="text-center text-xs text-gray-500 py-12">Select an execution run log card from the left grid list to load its sequential steps logs tracker metrics.</div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Tab 4: API Credentials saving */}
        {activeSubTab === "keys" && (
          <div className="space-y-6">
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">Integration API Credentials</h3>
              <form onSubmit={handleSaveKey} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Provider</label>
                    <select value={apiKeyForm.provider} onChange={(e) => setApiKeyForm({ ...apiKeyForm, provider: e.target.value })} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                      <option value="openai">OpenAI (GPT-4)</option>
                      <option value="gemini">Gemini Pro</option>
                      <option value="claude">Claude Sonnet</option>
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">API Key value</label>
                    <input type="password" placeholder="sk-..." value={apiKeyForm.value} onChange={(e) => setApiKeyForm({ ...apiKeyForm, value: e.target.value })} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  </div>
                </div>

                <div className="flex justify-end pt-3 border-t border-gray-800">
                  <button type="submit" className="px-6 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all">Save Encrypted Key</button>
                </div>
              </form>
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
