import React, { useState, useEffect } from "react";
import { Users, Plus, ShieldCheck, Trash2, Edit, Award, RefreshCw, BarChart2, BookOpen, Layers, Settings, Play } from "lucide-react";
import axios from "axios";

interface EmployeeManagerProps {
  backendUrl: string;
}

export const EmployeeManager: React.FC<EmployeeManagerProps> = ({ backendUrl }) => {
  const [activeSubTab, setActiveSubTab] = useState<"roster" | "marketplace" | "memory" | "analytics">("roster");
  const [authToken, setAuthToken] = useState("");
  
  // Data lists
  const [workspaces, setWorkspaces] = useState<any[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState("");
  
  const [baseEmployees, setBaseEmployees] = useState<any[]>([]);
  const [customEmployees, setCustomEmployees] = useState<any[]>([]);
  const [templates, setTemplates] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any[]>([]);
  
  // Selection
  const [selectedEmpId, setSelectedEmpId] = useState("");
  const [memories, setMemories] = useState<any[]>([]);
  const [newMemoryContent, setNewMemoryContent] = useState("");
  
  // Forms
  const [isEditing, setIsEditing] = useState(false);
  const [empForm, setEmpForm] = useState({
    employee_id: "",
    name: "",
    department: "Marketing",
    specialization: "",
    system_prompt: "",
    tools: [] as string[],
    knowledge_base: "",
    kpi_targets: {} as any
  });

  const availableTools = ["search", "email", "notion", "github", "s3"];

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
      loadEmployees();
      loadTemplates();
      loadAnalytics();
    }
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (selectedEmpId) {
      loadMemories(selectedEmpId);
    }
  }, [selectedEmpId]);

  // Load functions
  const loadWorkspaces = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workspaces`, getHeaders());
      setWorkspaces(res.data.workspaces);
      if (res.data.workspaces.length > 0) {
        setSelectedWorkspaceId(res.data.workspaces[0].workspace_id);
      }
    } catch (err) {
      console.error("Failed to load workspaces", err);
    }
  };

  const loadEmployees = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/employees?workspace_id=${selectedWorkspaceId}`, getHeaders());
      setBaseEmployees(res.data.base_employees);
      setCustomEmployees(res.data.custom_employees);
      if (res.data.custom_employees.length > 0 && !selectedEmpId) {
        setSelectedEmpId(res.data.custom_employees[0].employee_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadTemplates = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/employees/marketplace`, getHeaders());
      setTemplates(res.data.templates);
    } catch (err) {
      console.error(err);
    }
  };

  const loadMemories = async (empId: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/employees/${empId}/memory`, getHeaders());
      setMemories(res.data.memories);
    } catch (err) {
      console.error(err);
    }
  };

  const loadAnalytics = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/employees/analytics?workspace_id=${selectedWorkspaceId}`, getHeaders());
      setAnalytics(res.data.analytics);
    } catch (err) {
      console.error(err);
    }
  };

  // Actions
  const handleDeployTemplate = async (tpl: any) => {
    try {
      await axios.post(`${backendUrl}/api/v2/employees`, {
        name: tpl.name,
        department: tpl.department,
        specialization: tpl.specialization,
        system_prompt: tpl.system_prompt,
        tools: tpl.tools,
        workspace_id: selectedWorkspaceId
      }, getHeaders());
      loadEmployees();
      loadAnalytics();
      alert(`AI Template '${tpl.name}' deployed successfully into workspace!`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleSubmitEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (isEditing) {
        await axios.put(`${backendUrl}/api/v2/employees/${empForm.employee_id}`, empForm, getHeaders());
        alert("Employee profile successfully updated.");
      } else {
        await axios.post(`${backendUrl}/api/v2/employees`, {
          ...empForm,
          workspace_id: selectedWorkspaceId
        }, getHeaders());
        alert("Custom employee successfully created.");
      }
      setIsEditing(false);
      setEmpForm({
        employee_id: "",
        name: "",
        department: "Marketing",
        specialization: "",
        system_prompt: "",
        tools: [],
        knowledge_base: "",
        kpi_targets: {}
      });
      loadEmployees();
      loadAnalytics();
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleEditClick = (emp: any) => {
    setIsEditing(true);
    setEmpForm({
      employee_id: emp.employee_id,
      name: emp.name,
      department: emp.department,
      specialization: emp.specialization,
      system_prompt: emp.system_prompt,
      tools: emp.tools,
      knowledge_base: emp.knowledge_base || "",
      kpi_targets: emp.kpi_targets || {}
    });
  };

  const handleDeleteEmployee = async (empId: string) => {
    if (!confirm("Are you sure you want to decommission this custom AI Employee?")) return;
    try {
      await axios.delete(`${backendUrl}/api/v2/employees/${empId}`, getHeaders());
      loadEmployees();
      loadAnalytics();
      alert("AI Employee decommissioned successfully.");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleAddMemory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newMemoryContent.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/employees/${selectedEmpId}/memory`, {
        content: newMemoryContent
      }, getHeaders());
      setNewMemoryContent("");
      loadMemories(selectedEmpId);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const toggleTool = (tool: string) => {
    setEmpForm(prev => {
      const exist = prev.tools.includes(tool);
      return {
        ...prev,
        tools: exist ? prev.tools.filter(t => t !== tool) : [...prev.tools, tool]
      };
    });
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sub Tabs Panel */}
      <div className="lg:col-span-1 space-y-3">
        <div className="glass-card rounded-2xl p-4 border border-indigo-500/10 space-y-2">
          {/* Workspace select */}
          <div className="mb-4">
            <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Active workspace</label>
            <select value={selectedWorkspaceId} onChange={(e) => setSelectedWorkspaceId(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
              {workspaces.map((w) => (
                <option key={w.workspace_id} value={w.workspace_id}>{w.name}</option>
              ))}
            </select>
          </div>

          <button onClick={() => setActiveSubTab("roster")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "roster" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Users className="w-4 h-4" /> Active Roster
          </button>
          <button onClick={() => setActiveSubTab("marketplace")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "marketplace" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Layers className="w-4 h-4" /> Template Marketplace
          </button>
          <button onClick={() => setActiveSubTab("memory")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "memory" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <BookOpen className="w-4 h-4" /> Memory Inspector
          </button>
          <button onClick={() => setActiveSubTab("analytics")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "analytics" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <BarChart2 className="w-4 h-4" /> Usage Analytics
          </button>
        </div>
      </div>

      {/* Main Employee Manager Panel */}
      <div className="lg:col-span-3 space-y-6">
        
        {/* Tab 1: Active Roster & Create/Edit */}
        {activeSubTab === "roster" && (
          <div className="space-y-6">
            {/* Custom Dynamic Roster List */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">Custom Workspace Employees</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {customEmployees.map((emp) => (
                  <div key={emp.employee_id} className="p-4 rounded-xl bg-gray-900 border border-gray-850 flex justify-between items-start gap-4 hover:border-indigo-500/30 transition-all">
                    <div>
                      <div className="text-xs font-bold text-white">{emp.name}</div>
                      <div className="text-[10px] text-indigo-400 uppercase font-mono font-bold mt-0.5">{emp.department}</div>
                      <div className="text-[10px] text-gray-500 mt-2">{emp.specialization}</div>
                      <div className="flex gap-1.5 mt-3 flex-wrap">
                        {emp.tools.map((t: string) => (
                          <span key={t} className="px-1.5 py-0.5 bg-gray-850 border border-gray-800 rounded text-[9px] text-gray-400 uppercase font-mono">{t}</span>
                        ))}
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <button onClick={() => handleEditClick(emp)} className="p-1.5 rounded-lg bg-gray-850 border border-gray-850 hover:border-indigo-500/25 text-indigo-400 transition-all"><Edit className="w-3.5 h-3.5" /></button>
                      <button onClick={() => handleDeleteEmployee(emp.employee_id)} className="p-1.5 rounded-lg bg-gray-850 border border-gray-850 hover:border-red-500/25 text-red-400 transition-all"><Trash2 className="w-3.5 h-3.5" /></button>
                    </div>
                  </div>
                ))}
                {customEmployees.length === 0 && (
                  <div className="md:col-span-2 text-center text-xs text-gray-500 py-6">No custom dynamic AI employees created in this workspace. Deploy a template or use the form below.</div>
                )}
              </div>
            </div>

            {/* Create / Edit Form */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">{isEditing ? "Edit AI Employee Profile" : "Create Custom AI Employee"}</h3>
              <form onSubmit={handleSubmitEmployee} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Employee Name</label>
                    <input type="text" placeholder="e.g. Sales Copilot" value={empForm.name} onChange={(e) => setEmpForm({...empForm, name: e.target.value})} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  </div>
                  <div>
                    <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Department</label>
                    <select value={empForm.department} onChange={(e) => setEmpForm({...empForm, department: e.target.value})} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                      <option value="Executive">Executive</option>
                      <option value="Operations">Operations</option>
                      <option value="Marketing">Marketing</option>
                      <option value="Content">Content</option>
                      <option value="Finance">Finance</option>
                      <option value="Customer Success">Customer Success</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Specialization & KPI targets</label>
                  <input type="text" placeholder="e.g. Outbound conversion rates, lead pipeline optimization" value={empForm.specialization} onChange={(e) => setEmpForm({...empForm, specialization: e.target.value})} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                </div>

                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Custom System Prompt Override</label>
                  <textarea placeholder="Write instructions detailing personality traits, constraints, and output format models..." value={empForm.system_prompt} onChange={(e) => setEmpForm({...empForm, system_prompt: e.target.value})} className="w-full text-xs p-3 h-24 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500 resize-none font-mono" required />
                </div>

                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Knowledge Base Attachments (Text)</label>
                  <textarea placeholder="Paste background references, FAQs, documentation, or pricing lists..." value={empForm.knowledge_base} onChange={(e) => setEmpForm({...empForm, knowledge_base: e.target.value})} className="w-full text-xs p-3 h-20 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500 resize-none font-mono" />
                </div>

                {/* Allowed Tools Checkboxes */}
                <div>
                  <label className="block text-[10px] font-bold text-gray-400 uppercase mb-2">Allowed Capabilities (Programmatic Tools)</label>
                  <div className="flex gap-3 flex-wrap">
                    {availableTools.map((t) => (
                      <button type="button" key={t} onClick={() => toggleTool(t)} className={`px-3 py-1.5 rounded-lg text-[10px] font-bold uppercase transition-all border ${empForm.tools.includes(t) ? "bg-indigo-600/15 border-indigo-500 text-indigo-300" : "bg-gray-900 border-gray-800 text-gray-500 hover:text-gray-300"}`}>
                        {t}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-gray-800">
                  {isEditing && (
                    <button type="button" onClick={() => {
                      setIsEditing(false);
                      setEmpForm({ employee_id: "", name: "", department: "Marketing", specialization: "", system_prompt: "", tools: [], knowledge_base: "", kpi_targets: {} });
                    }} className="px-4 py-2.5 rounded-lg bg-gray-950 border border-gray-800 text-gray-400 text-xs font-bold hover:text-gray-200">Cancel</button>
                  )}
                  <button type="submit" className="px-6 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all">{isEditing ? "Save Configuration" : "Deploy Custom Employee"}</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Tab 2: Template Marketplace */}
        {activeSubTab === "marketplace" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">AI Employee Template Marketplace</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {templates.map((tpl) => (
                <div key={tpl.template_id} className="glass-card rounded-xl p-5 border border-gray-850 flex flex-col justify-between hover:border-indigo-500/30 transition-all">
                  <div className="space-y-3">
                    <div className="flex justify-between items-start">
                      <h4 className="text-xs font-bold text-white">{tpl.name}</h4>
                      <span className="px-2 py-0.5 rounded text-[8px] font-bold bg-indigo-500/10 text-indigo-400 border border-indigo-500/25 uppercase font-mono">{tpl.department}</span>
                    </div>
                    <p className="text-[10px] text-gray-400">{tpl.specialization}</p>
                    <div className="text-[9px] text-gray-500 font-mono line-clamp-2 bg-gray-950 p-2 rounded border border-gray-900">{tpl.system_prompt}</div>
                    <div className="flex gap-1.5 flex-wrap pt-2">
                      {tpl.tools.map((t: string) => (
                        <span key={t} className="px-1.5 py-0.5 bg-gray-900 border border-gray-850 rounded text-[9px] text-gray-400 uppercase font-mono">{t}</span>
                      ))}
                    </div>
                  </div>
                  <button onClick={() => handleDeployTemplate(tpl)} className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all mt-4 flex items-center justify-center gap-1.5"><Plus className="w-3.5 h-3.5" /> Deploy to Workspace</button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 3: Memory Inspector */}
        {activeSubTab === "memory" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <BookOpen className="w-4 h-4 text-indigo-400" /> Private Memory Inspector
              </h3>
              <select value={selectedEmpId} onChange={(e) => setSelectedEmpId(e.target.value)} className="text-xs p-2 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                {customEmployees.map((e) => (
                  <option key={e.employee_id} value={e.employee_id}>{e.name}</option>
                ))}
              </select>
            </div>

            {/* List memories */}
            <div className="space-y-3">
              <h4 className="text-[10px] font-bold text-gray-400 uppercase">Saved Context Constraints</h4>
              <div className="space-y-2">
                {memories.map((m) => (
                  <div key={m.memory_id} className="p-3 rounded-lg bg-gray-900 border border-gray-850 text-xs text-gray-300 font-mono">
                    {m.content}
                    <div className="text-[8px] text-gray-500 mt-1">Saved at {m.created_at.split("T")[0]}</div>
                  </div>
                ))}
                {memories.length === 0 && (
                  <div className="text-center text-xs text-gray-500 py-6 bg-gray-900 rounded-lg border border-gray-850">No private memory facts stored. Inject a constraint below.</div>
                )}
              </div>
            </div>

            {/* Add memory form */}
            <form onSubmit={handleAddMemory} className="grid grid-cols-1 md:grid-cols-4 gap-4 pt-4 border-t border-gray-800">
              <div className="md:col-span-3">
                <input type="text" placeholder="e.g. Always respond using professional French translation summaries." value={newMemoryContent} onChange={(e) => setNewMemoryContent(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500 font-mono" required />
              </div>
              <div>
                <button type="submit" className="w-full p-3 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all flex items-center justify-center gap-1"><Plus className="w-3.5 h-3.5" /> Save Fact</button>
              </div>
            </form>
          </div>
        )}

        {/* Tab 4: Usage Credit Analytics */}
        {activeSubTab === "analytics" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3 flex items-center gap-2">
              <BarChart2 className="w-4 h-4 text-indigo-400" /> credit Consumption Analytics
            </h3>
            
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="border-b border-gray-850 text-gray-500">
                    <th className="py-2">Employee Name</th>
                    <th>Department</th>
                    <th>Tasks Resolved</th>
                    <th className="text-right">Credits Consumed</th>
                  </tr>
                </thead>
                <tbody>
                  {analytics.map((an, idx) => (
                    <tr key={idx} className="border-b border-gray-900 text-gray-300">
                      <td className="py-2.5 font-bold">{an.name}</td>
                      <td className="uppercase font-mono text-[9px] text-indigo-400">{an.department}</td>
                      <td>{an.tasks_completed} runs</td>
                      <td className="text-right font-bold text-indigo-400">{an.credits_used} credits</td>
                    </tr>
                  ))}
                  {analytics.length === 0 && (
                    <tr>
                      <td colSpan={4} className="text-center py-6 text-gray-500">No dynamic employee runs recorded yet. Dispatched task executions will log usage credits here.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
