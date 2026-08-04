import React, { useState, useEffect } from "react";
import { Server, ShieldAlert, Cpu, HardDrive, ToggleLeft, Activity, RefreshCw, Plus, ShieldCheck } from "lucide-react";
import axios from "axios";

interface LaunchCenterProps {
  backendUrl: string;
}

export const LaunchCenter: React.FC<LaunchCenterProps> = ({ backendUrl }) => {
  const [authToken, setAuthToken] = useState("");
  const [activePanel, setActivePanel] = useState<"infra" | "backups" | "audit" | "sso">("infra");

  // State data
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [slaMetrics, setSlaMetrics] = useState<any>(null);
  const [workspaces, setWorkspaces] = useState<any[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState("");
  const [ssoConfig, setSsoConfig] = useState<any>(null);

  // Forms
  const [ssoForm, setSsoForm] = useState({
    provider_name: "okta",
    client_id: "",
    client_secret: "",
    tenant_id: "",
    metadata_url: ""
  });

  // Loading/Busy flags
  const [isBackingUp, setIsBackingUp] = useState(false);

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
    loadSlaMetrics();
    loadAuditLogs();
  }, [authToken]);

  useEffect(() => {
    if (selectedWorkspaceId) {
      loadSsoConfig(selectedWorkspaceId);
    }
  }, [selectedWorkspaceId]);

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

  const loadSlaMetrics = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/admin/sla`, getHeaders());
      setSlaMetrics(res.data.sla_metrics);
    } catch (err) {
      console.error(err);
    }
  };

  const loadAuditLogs = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/admin/audit-logs?limit=30`, getHeaders());
      setAuditLogs(res.data.audit_logs);
    } catch (err) {
      console.error(err);
    }
  };

  const loadSsoConfig = async (wspId: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/admin/sso?workspace_id=${wspId}`, getHeaders());
      setSsoConfig(res.data.sso_config);
      if (res.data.sso_config) {
        setSsoForm({
          provider_name: res.data.sso_config.provider_name,
          client_id: res.data.sso_config.client_id,
          client_secret: "••••••••••••••••",
          tenant_id: res.data.sso_config.tenant_id || "",
          metadata_url: res.data.sso_config.metadata_url || ""
        });
      } else {
        setSsoForm({
          provider_name: "okta",
          client_id: "",
          client_secret: "",
          tenant_id: "",
          metadata_url: ""
        });
      }
    } catch (err) {
      console.error(err);
    }
  };

  const handleConfigureSso = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await axios.post(`${backendUrl}/api/v2/admin/sso`, {
        workspace_id: selectedWorkspaceId,
        ...ssoForm
      }, getHeaders());
      loadSsoConfig(selectedWorkspaceId);
      loadAuditLogs();
      alert(`Single Sign-On (SSO) successfully provisioned with provider: ${ssoForm.provider_name}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const triggerDatabaseBackup = async () => {
    setIsBackingUp(true);
    try {
      const res = await axios.post(`${backendUrl}/api/v2/admin/backup`, {}, getHeaders());
      loadAuditLogs();
      alert(`Backup Complete! compressed tarball archive generated: ${res.data.backup_filepath}. ${res.data.message}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setIsBackingUp(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sidebar navigation selectors */}
      <div className="lg:col-span-1 space-y-3">
        <div className="glass-card rounded-2xl p-4 border border-indigo-500/10 space-y-2">
          
          {/* Workspace Selection */}
          <div className="space-y-1 mb-4 border-b border-gray-800 pb-3">
            <label className="block text-[9px] font-bold text-gray-500 uppercase">SaaS Enterprise Tenant</label>
            <select value={selectedWorkspaceId} onChange={(e) => setSelectedWorkspaceId(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
              {workspaces.map((w) => (
                <option key={w.workspace_id} value={w.workspace_id}>{w.name}</option>
              ))}
            </select>
          </div>

          <button onClick={() => setActivePanel("infra")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "infra" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Server className="w-4 h-4" /> Cluster Infrastructure
          </button>
          <button onClick={() => setActivePanel("backups")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "backups" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <HardDrive className="w-4 h-4" /> Backups & Disaster Recovery
          </button>
          <button onClick={() => setActivePanel("audit")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "audit" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <ShieldAlert className="w-4 h-4" /> Security Audit Log
          </button>
          <button onClick={() => setActivePanel("sso")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "sso" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <ToggleLeft className="w-4 h-4" /> Single Sign-On (SSO)
          </button>
        </div>
      </div>

      {/* Main Console display panel */}
      <div className="lg:col-span-3 space-y-6">
        
        {/* Panel 1: Docker Cluster Infrastructure */}
        {activePanel === "infra" && (
          <div className="space-y-6">
            {/* SLA gauges cards */}
            {slaMetrics && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                  <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">System SLA Uptime</span>
                  <span className="text-lg font-extrabold text-white mt-1 block flex items-center gap-1"><Activity className="w-4 h-4 text-emerald-400" /> {slaMetrics.uptime_percentage}%</span>
                </div>
                <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                  <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">SLA Health Status</span>
                  <span className="text-lg font-extrabold text-emerald-400 mt-1 block">{slaMetrics.availability_status}</span>
                </div>
                <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                  <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">Active Cluster Nodes</span>
                  <span className="text-lg font-extrabold text-white mt-1 block">{slaMetrics.active_container_nodes} Docker pods</span>
                </div>
                <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                  <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">Avg Latency Time</span>
                  <span className="text-lg font-extrabold text-white mt-1 block">{slaMetrics.avg_response_time_ms} ms</span>
                </div>
              </div>
            )}

            {/* Docker services container cards */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3 flex justify-between items-center">
                <span>Docker cluster container services</span>
                <button onClick={loadSlaMetrics} className="p-1 hover:bg-gray-800 rounded transition-all"><RefreshCw className="w-3.5 h-3.5 text-gray-400" /></button>
              </h3>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {/* 1. API gateway container */}
                <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 flex items-center justify-between">
                  <div>
                    <h4 className="text-xs font-bold text-white flex items-center gap-1.5"><Cpu className="w-4 h-4 text-indigo-400" /> aios-backend-gateway</h4>
                    <span className="text-[8px] font-mono text-emerald-400 bg-emerald-500/10 px-1 rounded mt-1 inline-block">RUNNING</span>
                  </div>
                  <div className="text-right text-[10px] font-mono text-gray-400 space-y-0.5">
                    <div>CPU: {slaMetrics ? slaMetrics.system_load_cpu : "12.4"}%</div>
                    <div>MEM: {slaMetrics ? slaMetrics.system_load_mem_mb : "345"} MB</div>
                  </div>
                </div>

                {/* 2. Redis Container */}
                <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 flex items-center justify-between">
                  <div>
                    <h4 className="text-xs font-bold text-white flex items-center gap-1.5"><Server className="w-4 h-4 text-indigo-400" /> aios-redis-cache</h4>
                    <span className="text-[8px] font-mono text-emerald-400 bg-emerald-500/10 px-1 rounded mt-1 inline-block">RUNNING</span>
                  </div>
                  <div className="text-right text-[10px] font-mono text-gray-400 space-y-0.5">
                    <div>CPU: 1.1%</div>
                    <div>MEM: 45 MB</div>
                  </div>
                </div>

                {/* 3. Postgres container */}
                <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 flex items-center justify-between">
                  <div>
                    <h4 className="text-xs font-bold text-white flex items-center gap-1.5"><HardDrive className="w-4 h-4 text-indigo-400" /> aios-postgres-db</h4>
                    <span className="text-[8px] font-mono text-emerald-400 bg-emerald-500/10 px-1 rounded mt-1 inline-block">RUNNING</span>
                  </div>
                  <div className="text-right text-[10px] font-mono text-gray-400 space-y-0.5">
                    <div>CPU: 4.8%</div>
                    <div>MEM: 125 MB</div>
                  </div>
                </div>

                {/* 4. Frontend Web */}
                <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 flex items-center justify-between">
                  <div>
                    <h4 className="text-xs font-bold text-white flex items-center gap-1.5"><Cpu className="w-4 h-4 text-indigo-400" /> aios-frontend-web</h4>
                    <span className="text-[8px] font-mono text-emerald-400 bg-emerald-500/10 px-1 rounded mt-1 inline-block">RUNNING</span>
                  </div>
                  <div className="text-right text-[10px] font-mono text-gray-400 space-y-0.5">
                    <div>CPU: 2.3%</div>
                    <div>MEM: 82 MB</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Panel 2: Backups & Disaster Recovery */}
        {activePanel === "backups" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Backups & Recovery manager</h3>
              <button onClick={triggerDatabaseBackup} disabled={isBackingUp} className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all disabled:opacity-50">
                {isBackingUp ? "Compacting databases..." : "Trigger Manual Backup"}
              </button>
            </div>

            <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 space-y-3">
              <h4 className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider">Production Backup Policies</h4>
              <p className="text-xs text-gray-400 leading-relaxed">
                Backups are automatically processed using gzip tar compression. Database files (<strong>auth.db</strong> and <strong>memory.db</strong>) are compressed and securely uploaded onto our simulated AWS S3 production bucket resource index <code>aios-db-production-backups</code>.
              </p>
            </div>

            <div className="space-y-3">
              <h4 className="text-[10px] font-bold text-gray-400 uppercase">Recent Backup Archives</h4>
              <div className="p-3 rounded-lg bg-gray-900 border border-gray-850 flex items-center justify-between text-xs">
                <div>
                  <span className="font-mono text-white">aios_backup_latest.tar.gz</span>
                  <span className="block text-[9px] text-gray-500 font-mono mt-0.5">Bucket: aios-db-production-backups | size: ~260 KB</span>
                </div>
                <span className="text-[8px] font-bold text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded">S3 UPLOADED</span>
              </div>
            </div>
          </div>
        )}

        {/* Panel 3: Security Audit Log Trail */}
        {activePanel === "audit" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Security Audit Logs trail</h3>
              <button onClick={loadAuditLogs} className="p-1 hover:bg-gray-800 rounded transition-all"><RefreshCw className="w-3.5 h-3.5 text-gray-400" /></button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left border-collapse">
                <thead>
                  <tr className="border-b border-gray-800 text-[10px] text-gray-500 uppercase font-mono">
                    <th className="py-2.5">Log ID</th>
                    <th className="py-2.5">User</th>
                    <th className="py-2.5">Action Event</th>
                    <th className="py-2.5">IP Address</th>
                    <th className="py-2.5">Status</th>
                    <th className="py-2.5 text-right">Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.map((log) => (
                    <tr key={log.log_id} className="border-b border-gray-850 hover:bg-gray-900/40">
                      <td className="py-3 font-mono text-indigo-400">{log.log_id}</td>
                      <td className="py-3 text-white">{log.user_id || "SYSTEM"}</td>
                      <td className="py-3 text-gray-300 font-mono text-[11px]">{log.action}</td>
                      <td className="py-3 font-mono text-gray-500">{log.ip_address}</td>
                      <td className="py-3">
                        <span className={`text-[8px] font-bold px-1.5 py-0.5 rounded ${log.status === "SUCCESS" ? "text-emerald-400 bg-emerald-500/10" : "text-rose-400 bg-rose-500/10"}`}>{log.status}</span>
                      </td>
                      <td className="py-3 text-right text-gray-500 font-mono text-[10px]">{log.created_at.replace("T", " ").split(".")[0]}</td>
                    </tr>
                  ))}
                  {auditLogs.length === 0 && (
                    <tr>
                      <td colSpan={6} className="text-center text-gray-500 py-12">No audit logs available. Log in or trigger events to populate.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Panel 4: Single Sign-On (SSO) configuration */}
        {activePanel === "sso" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <h3 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-3">Single Sign-On (SSO) provisioning</h3>
            
            <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
              
              {/* Form panel */}
              <div className="lg:col-span-3">
                <form onSubmit={handleConfigureSso} className="space-y-4">
                  <div>
                    <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">SSO Provider Name</label>
                    <select value={ssoForm.provider_name} onChange={(e) => setSsoForm({ ...ssoForm, provider_name: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                      <option value="okta">Okta Enterprise Authenticator</option>
                      <option value="azure_ad">Azure Active Directory (AzureAD)</option>
                    </select>
                  </div>
                  
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">SSO Client ID</label>
                      <input type="text" placeholder="e.g. okta-client-123" value={ssoForm.client_id} onChange={(e) => setSsoForm({ ...ssoForm, client_id: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                    </div>
                    <div>
                      <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">SSO Client Secret</label>
                      <input type="password" placeholder="••••••••••••••••" value={ssoForm.client_secret} onChange={(e) => setSsoForm({ ...ssoForm, client_secret: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Tenant ID (Optional)</label>
                      <input type="text" placeholder="e.g. Microsoft Tenant ID" value={ssoForm.tenant_id} onChange={(e) => setSsoForm({ ...ssoForm, tenant_id: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" />
                    </div>
                    <div>
                      <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Metadata URL (Optional)</label>
                      <input type="text" placeholder="https://okta.domain.com/oauth..." value={ssoForm.metadata_url} onChange={(e) => setSsoForm({ ...ssoForm, metadata_url: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" />
                    </div>
                  </div>

                  <button type="submit" className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all">Save SSO Configuration</button>
                </form>
              </div>

              {/* Status check info panel */}
              <div className="lg:col-span-2 space-y-4">
                <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 space-y-3">
                  <h4 className="text-[10px] font-bold text-gray-400 uppercase flex items-center gap-1.5"><ShieldCheck className="w-4 h-4 text-emerald-400" /> Connection Status</h4>
                  {ssoConfig ? (
                    <div className="space-y-2 text-xs">
                      <div className="flex justify-between">
                        <span className="text-gray-500">Provider</span>
                        <span className="text-white font-bold">{ssoConfig.provider_name.toUpperCase()}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-500">Client ID</span>
                        <span className="text-white font-mono">{ssoConfig.client_id}</span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-gray-500">Provisioned At</span>
                        <span className="text-white font-mono text-[10px]">{ssoConfig.created_at.split("T")[0]}</span>
                      </div>
                      <span className="text-[8px] font-bold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded mt-2 inline-block">SSO ACTIVE READY</span>
                    </div>
                  ) : (
                    <p className="text-xs text-gray-500 leading-relaxed">No active SSO client is configured for this workspace. Configure provider credentials to activate enterprise authentication.</p>
                  )}
                </div>
              </div>

            </div>
          </div>
        )}

      </div>
    </div>
  );
};
