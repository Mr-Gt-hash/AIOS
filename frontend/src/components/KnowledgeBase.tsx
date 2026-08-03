import React, { useState, useEffect } from "react";
import { UploadCloud, Globe, Search, Database, Trash2, Cpu, CheckCircle, Terminal, HelpCircle, Layers } from "lucide-react";
import axios from "axios";

interface KnowledgeBaseProps {
  backendUrl: string;
}

export const KnowledgeBase: React.FC<KnowledgeBaseProps> = ({ backendUrl }) => {
  const [authToken, setAuthToken] = useState("");
  const [activePanel, setActivePanel] = useState<"index" | "search" | "orchestrator">("index");

  // Document states
  const [documents, setDocuments] = useState<any[]>([]);
  const [docForm, setDocForm] = useState({ title: "", content: "" });
  const [urlForm, setUrlForm] = useState({ url: "" });

  // Search/RAG states
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);

  // Multi-agent Orchestrator Planner states
  const [plannerQuery, setPlannerQuery] = useState("");
  const [plannedSubtasks, setPlannedSubtasks] = useState<any[]>([]);
  const [plannerResults, setPlannerResults] = useState<any[]>([]);
  const [aggregatedOutput, setAggregatedOutput] = useState<any>(null);
  const [isPlanning, setIsPlanning] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem("token") || "";
    setAuthToken(token);
  }, []);

  const getHeaders = () => ({
    headers: { Authorization: `Bearer ${authToken}` }
  });

  useEffect(() => {
    if (!authToken) return;
    loadDocuments();
  }, [authToken]);

  const loadDocuments = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/knowledge/documents`, getHeaders());
      setDocuments(res.data.documents);
    } catch (err) {
      console.error(err);
    }
  };

  const handleUploadDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!docForm.title.trim() || !docForm.content.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/knowledge/upload`, docForm, getHeaders());
      setDocForm({ title: "", content: "" });
      loadDocuments();
      alert("Document successfully indexed into semantic vector memory!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleScrapeUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!urlForm.url.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/knowledge/scrape`, urlForm, getHeaders());
      setUrlForm({ url: "" });
      loadDocuments();
      alert("URL scraped and indexed successfully!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleDeleteDoc = async (docId: str) => {
    if (!confirm("Decommission this document from indexed memory?")) return;
    try {
      await axios.delete(`${backendUrl}/api/v2/knowledge/documents/${docId}`, getHeaders());
      loadDocuments();
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleSemanticSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    try {
      const res = await axios.post(`${backendUrl}/api/v2/knowledge/search`, { query: searchQuery, top_k: 3 }, getHeaders());
      setSearchResults(res.data.matches);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleOrchestratePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!plannerQuery.trim()) return;
    setIsPlanning(true);
    setPlannedSubtasks([]);
    setPlannerResults([]);
    setAggregatedOutput(null);

    try {
      const res = await axios.post(`${backendUrl}/api/v2/manager/plan`, { query: plannerQuery }, getHeaders());
      const planData = res.data.plan_data;
      setPlannedSubtasks(planData.plan);
      setPlannerResults(planData.results);
      setAggregatedOutput(planData.aggregation);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setIsPlanning(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sidebar sub tabs layout */}
      <div className="lg:col-span-1 space-y-3">
        <div className="glass-card rounded-2xl p-4 border border-indigo-500/10 space-y-2">
          <button onClick={() => setActivePanel("index")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "index" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Database className="w-4 h-4" /> Index Documents
          </button>
          <button onClick={() => setActivePanel("search")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "search" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Search className="w-4 h-4" /> Semantic Query Tester
          </button>
          <button onClick={() => setActivePanel("orchestrator")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "orchestrator" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Cpu className="w-4 h-4" /> AI OS Orchestrator Plan
          </button>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="lg:col-span-3 space-y-6">
        
        {/* Panel 1: Document Upload & List */}
        {activePanel === "index" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Forms card */}
            <div className="lg:col-span-1 space-y-4">
              {/* Document upload form */}
              <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-3">
                <h4 className="text-[10px] font-bold text-white uppercase tracking-wider flex items-center gap-1.5"><UploadCloud className="w-4 h-4 text-indigo-400" /> Upload Document</h4>
                <form onSubmit={handleUploadDoc} className="space-y-3">
                  <input type="text" placeholder="Doc Title (e.g. Q3 Financial)" value={docForm.title} onChange={(e) => setDocForm({ ...docForm, title: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  <textarea placeholder="Paste document content..." value={docForm.content} onChange={(e) => setDocForm({ ...docForm, content: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500 min-h-[100px]" required />
                  <button type="submit" className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all">Index Content</button>
                </form>
              </div>

              {/* URL Scraping form */}
              <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-3">
                <h4 className="text-[10px] font-bold text-white uppercase tracking-wider flex items-center gap-1.5"><Globe className="w-4 h-4 text-indigo-400" /> Scrape Web Resource</h4>
                <form onSubmit={handleScrapeUrl} className="space-y-3">
                  <input type="url" placeholder="https://domain.com/docs" value={urlForm.url} onChange={(e) => setUrlForm({ url: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  <button type="submit" className="w-full py-2 bg-indigo-600/20 border border-indigo-500/20 text-indigo-300 hover:bg-indigo-600 hover:text-white text-xs font-bold rounded-lg transition-all">Scrape URL</button>
                </form>
              </div>
            </div>

            {/* List document index cards */}
            <div className="lg:col-span-2 glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3 flex items-center gap-2"><Database className="w-4 h-4 text-indigo-400" /> Indexed Knowledge Base Resource Documents</h3>
              <div className="space-y-3 max-h-[400px] overflow-y-auto pr-1">
                {documents.map((doc) => (
                  <div key={doc.doc_id} className="p-4 rounded-xl bg-gray-900 border border-gray-850 flex items-center justify-between gap-4">
                    <div>
                      <h4 className="text-xs font-bold text-white">{doc.title}</h4>
                      <p className="text-[9px] text-gray-500 mt-1 font-mono">Doc ID: {doc.doc_id} | Type: {doc.source_type} {doc.source_url ? `(${doc.source_url})` : ""}</p>
                    </div>
                    <button onClick={() => handleDeleteDoc(doc.doc_id)} className="p-1.5 bg-gray-850 hover:bg-red-500/10 border border-gray-800 text-red-400 rounded-lg transition-all"><Trash2 className="w-3.5 h-3.5" /></button>
                  </div>
                ))}
                {documents.length === 0 && (
                  <div className="text-center text-xs text-gray-500 py-12">No document source indexed. Upload file text or index website URLs above.</div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* Panel 2: Semantic Search Query Tester */}
        {activePanel === "search" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">Vector Cosine Semantic Search tester</h3>
            <form onSubmit={handleSemanticSearch} className="flex gap-2">
              <input type="text" placeholder="Type semantic query (e.g. SEO metrics, checkout failures)..." value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
              <button type="submit" className="px-6 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all flex items-center gap-1.5"><Search className="w-4 h-4" /> Search</button>
            </form>

            <div className="space-y-4">
              {searchResults.map((match, idx) => (
                <div key={match.chunk_id} className="p-4 rounded-xl bg-gray-900/60 border border-gray-850 space-y-2">
                  <div className="flex justify-between items-center text-[10px] font-mono border-b border-gray-800 pb-1 mb-1.5">
                    <span className="text-indigo-400 font-bold">{idx + 1}. {match.title}</span>
                    <span className="text-emerald-400 font-bold bg-emerald-500/10 px-1.5 py-0.5 rounded">Similarity Score: {match.score}</span>
                  </div>
                  <p className="text-xs text-gray-300 leading-relaxed font-sans">{match.content}</p>
                </div>
              ))}
              {searchResults.length === 0 && (
                <div className="text-center text-xs text-gray-500 py-12">Enter a semantic lookup query. The vector engine scores and returns top overlapping chunks.</div>
              )}
            </div>
          </div>
        )}

        {/* Panel 3: Orchestrator Multi-agent planner queries */}
        {activePanel === "orchestrator" && (
          <div className="space-y-6">
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3 flex items-center gap-2"><Cpu className="w-4 h-4 text-indigo-400" /> AI Core Orchestrator Collaboration Planner</h3>
              <form onSubmit={handleOrchestratePlan} className="flex gap-2">
                <input type="text" placeholder="Type prompt that requires task planning (e.g. Conduct market research and write proposal)..." value={plannerQuery} onChange={(e) => setPlannerQuery(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                <button type="submit" disabled={isPlanning} className="px-6 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all disabled:opacity-50 flex items-center gap-1.5"><Terminal className="w-4 h-4" /> {isPlanning ? "Planning..." : "Orchestrate"}</button>
              </form>
            </div>

            {/* Display planned subtasks sequential run */}
            {(plannedSubtasks.length > 0 || plannerResults.length > 0) && (
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-fadeIn">
                {/* Steps flowchart */}
                <div className="lg:col-span-1 glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-4">
                  <h4 className="text-[10px] font-bold text-gray-400 uppercase border-b border-gray-800 pb-2">Orchestration Steps Plan</h4>
                  <div className="space-y-4 relative pl-3 before:absolute before:left-3 before:top-4 before:bottom-4 before:w-0.5 before:bg-gray-800">
                    {plannedSubtasks.map((st, idx) => (
                      <div key={idx} className="relative pl-6 space-y-1">
                        <div className="absolute left-[-5px] top-1 w-3 h-3 rounded-full bg-indigo-500 border border-gray-950 shadow-glow shadow-indigo-500/50" />
                        <div className="text-[10px] uppercase font-mono text-indigo-400">{st.employee}</div>
                        <div className="text-xs font-bold text-white">{st.action}</div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Subtask execution outputs */}
                <div className="lg:col-span-2 space-y-4">
                  {/* Aggregated Final output summary */}
                  {aggregatedOutput && (
                    <div className="glass-card rounded-2xl p-5 border border-emerald-500/20 bg-emerald-950/10 space-y-2">
                      <h4 className="text-[10px] font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-1.5"><CheckCircle className="w-4 h-4 text-emerald-400" /> Reasoning Pipeline Complete Response</h4>
                      <p className="text-xs text-gray-200 leading-relaxed font-sans">{aggregatedOutput.aggregated_output?.summary || "Tasks executed successfully."}</p>
                      <div className="text-[9px] text-gray-500 font-mono mt-1 pt-1.5 border-t border-gray-850">
                        Tokens Used: {aggregatedOutput.total_tokens_used} | Active Agents: {aggregatedOutput.tasks_completed} (success) | {aggregatedOutput.tasks_failed} (failed)
                      </div>
                    </div>
                  )}

                  {/* Individual agent executions steps log details */}
                  <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-3">
                    <h4 className="text-[10px] font-bold text-white uppercase tracking-wider flex items-center gap-1.5"><Layers className="w-4 h-4 text-indigo-400" /> Individual Agent Execution Logs</h4>
                    <div className="space-y-3">
                      {plannerResults.map((r) => (
                        <div key={r.task_id} className="p-3.5 rounded-xl bg-gray-900 border border-gray-850 space-y-1 text-xs">
                          <div className="flex justify-between items-center text-[10px] font-mono border-b border-gray-850 pb-1 mb-1">
                            <span className="text-indigo-400 font-bold">{r.employee_name} ({r.employee_id})</span>
                            <span className="text-emerald-400 font-bold bg-emerald-500/10 px-1.5 py-0.5 rounded">{r.status}</span>
                          </div>
                          <p className="text-gray-300 leading-relaxed">{r.output_data?.summary || "Execution complete."}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

          </div>
        )}

      </div>
    </div>
  );
};
