import React, { useState, useEffect } from "react";
import { Users, CreditCard, User, ShieldAlert, Key, Plus, LogOut, CheckCircle, RefreshCw, Send, Sparkles, HelpCircle } from "lucide-react";
import axios from "axios";

interface SaaSDashboardProps {
  backendUrl: string;
}

export const SaaSDashboard: React.FC<SaaSDashboardProps> = ({ backendUrl }) => {
  const [activeSubTab, setActiveSubTab] = useState<"workspace" | "billing" | "profile" | "admin">("workspace");
  const [authToken, setAuthToken] = useState<string>("");
  
  // States
  const [workspaces, setWorkspaces] = useState<any[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState<string>("");
  const [members, setMembers] = useState<any[]>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [joinToken, setJoinToken] = useState("");
  const [newWorkspaceName, setNewWorkspaceName] = useState("");

  const [subscription, setSubscription] = useState<any>(null);
  const [transactions, setTransactions] = useState<any[]>([]);
  const [billingCycle, setBillingCycle] = useState<"monthly" | "yearly">("monthly");

  const [profile, setProfile] = useState<any>(null);
  const [apiKeys, setApiKeys] = useState<any[]>([]);
  const [newKeyDesc, setNewKeyDesc] = useState("");

  const [adminUsers, setAdminUsers] = useState<any[]>([]);
  const [adminStats, setAdminStats] = useState<any>(null);

  // Load auth token on mount
  useEffect(() => {
    // Attempt to parse token from localStorage or standard local token flows
    const token = localStorage.getItem("token") || "";
    setAuthToken(token);
  }, []);

  const getHeaders = () => ({
    headers: { Authorization: `Bearer ${authToken}` }
  });

  // Load initial configurations
  useEffect(() => {
    if (!authToken) return;
    loadWorkspaces();
    loadSubscription();
    loadProfile();
    loadAPIKeys();
  }, [authToken]);

  useEffect(() => {
    if (selectedWorkspaceId) {
      loadMembers(selectedWorkspaceId);
    }
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (activeSubTab === "admin" && profile?.roles?.includes("admin")) {
      loadAdminPanel();
    }
  }, [activeSubTab, profile]);

  // API calls
  const loadWorkspaces = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workspaces`, getHeaders());
      setWorkspaces(res.data.workspaces);
      if (res.data.workspaces.length > 0 && !selectedWorkspaceId) {
        setSelectedWorkspaceId(res.data.workspaces[0].workspace_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadMembers = async (wspId: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/workspaces/${wspId}/members`, getHeaders());
      setMembers(res.data.members);
    } catch (err) {
      console.error(err);
    }
  };

  const loadSubscription = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/billing/subscription`, getHeaders());
      setSubscription(res.data);
      const txRes = await axios.get(`${backendUrl}/api/v2/billing/transactions`, getHeaders());
      setTransactions(txRes.data.transactions);
    } catch (err) {
      console.error(err);
    }
  };

  const loadProfile = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/profile`, getHeaders());
      setProfile(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const loadAPIKeys = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/profile/apikeys`, getHeaders());
      setApiKeys(res.data.api_keys);
    } catch (err) {
      console.error(err);
    }
  };

  const loadAdminPanel = async () => {
    try {
      const resUsers = await axios.get(`${backendUrl}/api/v2/admin/users`, getHeaders());
      setAdminUsers(resUsers.data.users);
      const resStats = await axios.get(`${backendUrl}/api/v2/admin/stats`, getHeaders());
      setAdminStats(resStats.data.stats);
    } catch (err) {
      console.error(err);
    }
  };

  // Actions
  const handleCreateWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newWorkspaceName.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/workspaces`, { name: newWorkspaceName, type: "team" }, getHeaders());
      setNewWorkspaceName("");
      loadWorkspaces();
      alert("Workspace successfully created.");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;
    try {
      const res = await axios.post(`${backendUrl}/api/v2/workspaces/${selectedWorkspaceId}/invite`, { email: inviteEmail }, getHeaders());
      setInviteEmail("");
      alert(`Workspace invitation generated! Token: ${res.data.token}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleJoin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!joinToken.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/workspaces/join`, { token: joinToken }, getHeaders());
      setJoinToken("");
      loadWorkspaces();
      alert("Workspace joined successfully!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleCheckout = async (plan: string) => {
    if (!subscription?.workspace_id) return;
    try {
      const res = await axios.post(`${backendUrl}/api/v2/billing/checkout`, {
        plan,
        billing_cycle: billingCycle,
        workspace_id: subscription.workspace_id
      }, getHeaders());
      // Open simulated Stripe checkout url in new tab
      window.open(res.data.checkout_url, "_blank");
      alert("Simulated checkout window spawned. Refresh subscription state after processing.");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleCreateAPIKey = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newKeyDesc.trim()) return;
    try {
      const res = await axios.post(`${backendUrl}/api/v2/profile/apikeys`, { description: newKeyDesc }, getHeaders());
      setNewKeyDesc("");
      loadAPIKeys();
      alert(`API Key Generated! Store this safely: ${res.data.api_key}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleRevokeAPIKey = async (keyId: string) => {
    if (!confirm("Revoke this API key? Connections utilizing it will fail.")) return;
    try {
      await axios.delete(`${backendUrl}/api/v2/profile/apikeys/${keyId}`, getHeaders());
      loadAPIKeys();
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  if (!authToken) {
    return (
      <div className="glass-card rounded-2xl p-8 border border-red-500/20 text-center max-w-lg mx-auto space-y-4">
        <ShieldAlert className="w-12 h-12 text-red-400 mx-auto" />
        <h3 className="text-sm font-bold uppercase tracking-wider text-white">Authentication Required</h3>
        <p className="text-xs text-gray-400">
          SaaS Portal features are restricted to authenticated accounts. Please log in using the voice assistant or Auth endpoints.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sub Tabs Panel */}
      <div className="lg:col-span-1 space-y-3">
        <div className="glass-card rounded-2xl p-4 border border-indigo-500/10 space-y-2">
          <button onClick={() => setActiveSubTab("workspace")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "workspace" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Users className="w-4 h-4" /> Workspace System
          </button>
          <button onClick={() => setActiveSubTab("billing")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "billing" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <CreditCard className="w-4 h-4" /> SaaS Subscription
          </button>
          <button onClick={() => setActiveSubTab("profile")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "profile" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <User className="w-4 h-4" /> Profile & API Keys
          </button>
          {profile?.roles?.includes("admin") && (
            <button onClick={() => setActiveSubTab("admin")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activeSubTab === "admin" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
              <ShieldAlert className="w-4 h-4" /> Admin Console
            </button>
          )}
        </div>
      </div>

      {/* Main SaaS Display Panel */}
      <div className="lg:col-span-3 space-y-6">
        
        {/* Tab 1: Workspace Management */}
        {activeSubTab === "workspace" && (
          <div className="space-y-6">
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
              <div className="flex justify-between items-center border-b border-gray-800 pb-3">
                <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                  <Users className="w-4 h-4 text-indigo-400" /> Active Workspace Members
                </h3>
                <select value={selectedWorkspaceId} onChange={(e) => setSelectedWorkspaceId(e.target.value)} className="text-xs p-2 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                  {workspaces.map((w) => (
                    <option key={w.workspace_id} value={w.workspace_id}>{w.name} ({w.type})</option>
                  ))}
                </select>
              </div>

              {/* Members table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-gray-850 text-gray-500">
                      <th className="py-2.5">Teammate Username</th>
                      <th>Role</th>
                      <th>Joined Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {members.map((m, idx) => (
                      <tr key={idx} className="border-b border-gray-900 text-gray-300">
                        <td className="py-2.5 font-bold">{m.username}</td>
                        <td className="uppercase text-[10px] text-indigo-400 font-mono font-bold">{m.role}</td>
                        <td className="text-gray-500">{m.joined_at.split("T")[0]}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Send Invitation Form */}
              <form onSubmit={handleInvite} className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4 border-t border-gray-800">
                <div className="md:col-span-2">
                  <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Invite Colleague by Email</label>
                  <input type="email" placeholder="colleague@domain.com" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                </div>
                <div className="flex items-end">
                  <button type="submit" className="w-full p-3 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all flex items-center justify-center gap-1.5">
                    <Send className="w-3.5 h-3.5" /> Dispatch Invite
                  </button>
                </div>
              </form>
            </div>

            {/* Join Workspace / Create Workspace row */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-4">
                <h4 className="text-xs font-bold text-white uppercase tracking-wider">Join Team Workspace</h4>
                <form onSubmit={handleJoin} className="space-y-3">
                  <input type="text" placeholder="tok_xxxxx" value={joinToken} onChange={(e) => setJoinToken(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  <button type="submit" className="w-full p-2.5 rounded-lg bg-gray-850 hover:bg-gray-800 text-white text-xs font-bold transition-all">Join Workspace</button>
                </form>
              </div>

              <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-4">
                <h4 className="text-xs font-bold text-white uppercase tracking-wider">Create New Workspace</h4>
                <form onSubmit={handleCreateWorkspace} className="space-y-3">
                  <input type="text" placeholder="e.g. Sales Department" value={newWorkspaceName} onChange={(e) => setNewWorkspaceName(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  <button type="submit" className="w-full p-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all">Create Team Workspace</button>
                </form>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Billing & Pricing Tiers */}
        {activeSubTab === "billing" && (
          <div className="space-y-6">
            {/* Credit usage widget */}
            <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 grid grid-cols-2 gap-6">
              <div>
                <div className="text-[10px] text-gray-500 uppercase font-bold">Active Sub Plan</div>
                <div className="text-xl font-extrabold text-white uppercase mt-0.5">{subscription?.plan || "free"} Plan</div>
              </div>
              <div className="text-right">
                <div className="text-[10px] text-gray-500 uppercase font-bold">Remaining AI Credits</div>
                <div className="text-xl font-extrabold text-indigo-400 mt-0.5">{subscription?.credits_remaining || 100} / {subscription?.credits_total || 100}</div>
              </div>
            </div>

            {/* Pricing grids */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Free Plan */}
              <div className="glass-card rounded-2xl p-5 border border-gray-850 space-y-4 relative flex flex-col justify-between">
                <div className="space-y-3">
                  <h4 className="text-xs font-bold text-gray-300 uppercase">Free Plan</h4>
                  <div className="text-2xl font-black text-white">$0 <span className="text-xs text-gray-500">/ mo</span></div>
                  <ul className="text-[11px] text-gray-400 space-y-2 pt-2">
                    <li className="flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-indigo-400" /> 100 credits included</li>
                    <li className="flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-indigo-400" /> 1 Team Workspace</li>
                  </ul>
                </div>
                <button disabled className="w-full py-2 rounded-lg bg-gray-900 border border-gray-800 text-gray-500 text-xs font-bold mt-4">Current Plan</button>
              </div>

              {/* Pro Plan */}
              <div className="glass-card rounded-2xl p-5 border border-indigo-500/30 space-y-4 relative flex flex-col justify-between shadow-lg shadow-indigo-500/5">
                <div className="absolute top-3 right-3 text-[9px] font-bold bg-indigo-500/10 border border-indigo-500/25 px-2 py-0.5 text-indigo-400 rounded-full">POPULAR</div>
                <div className="space-y-3">
                  <h4 className="text-xs font-bold text-indigo-300 uppercase">Pro Plan</h4>
                  <div className="text-2xl font-black text-white">$29 <span className="text-xs text-gray-500">/ mo</span></div>
                  <ul className="text-[11px] text-gray-400 space-y-2 pt-2">
                    <li className="flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-cyan-400" /> 1,000 monthly credits</li>
                    <li className="flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-cyan-400" /> Unlimited Team Workspaces</li>
                  </ul>
                </div>
                <button onClick={() => handleCheckout("pro")} className="w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all mt-4">Upgrade Plan</button>
              </div>

              {/* Enterprise Plan */}
              <div className="glass-card rounded-2xl p-5 border border-gray-850 space-y-4 relative flex flex-col justify-between">
                <div className="space-y-3">
                  <h4 className="text-xs font-bold text-gray-300 uppercase">Enterprise</h4>
                  <div className="text-2xl font-black text-white">$199 <span className="text-xs text-gray-500">/ mo</span></div>
                  <ul className="text-[11px] text-gray-400 space-y-2 pt-2">
                    <li className="flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-indigo-400" /> 5,000 monthly credits</li>
                    <li className="flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-indigo-400" /> Priority LLM execution queues</li>
                  </ul>
                </div>
                <button onClick={() => handleCheckout("enterprise")} className="w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all mt-4">Contact Sales</button>
              </div>
            </div>

            {/* Transactions receipts */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Payment Transactions History</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-gray-850 text-gray-500">
                      <th className="py-2">Receipt ID</th>
                      <th>Amount</th>
                      <th>Status</th>
                      <th>Date</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transactions.map((tx, idx) => (
                      <tr key={idx} className="border-b border-gray-900 text-gray-300">
                        <td className="py-2.5 font-mono text-[10px] text-gray-400">{tx.transaction_id}</td>
                        <td className="font-bold">${tx.amount.toFixed(2)} USD</td>
                        <td className="uppercase text-[9px] text-emerald-400 font-bold">{tx.status}</td>
                        <td className="text-gray-500">{tx.created_at.split("T")[0]}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: Profile & API Keys */}
        {activeSubTab === "profile" && (
          <div className="space-y-6">
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Custom Profile Preferences</h3>
              {profile && (
                <div className="flex items-center gap-4">
                  <img src={profile.avatar_url} className="w-12 h-12 rounded-full border border-gray-850 bg-gray-900 p-1" alt="Avatar" />
                  <div>
                    <h4 className="text-sm font-bold text-white">{profile.username}</h4>
                    <p className="text-[11px] text-gray-500">{profile.email || "No email set"}</p>
                  </div>
                </div>
              )}
            </div>

            {/* API Keys management */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
                <Key className="w-4 h-4 text-indigo-400" /> Active Programmatic API Keys
              </h3>

              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-gray-850 text-gray-500">
                      <th className="py-2">Key ID</th>
                      <th>Description</th>
                      <th>Expires At</th>
                      <th className="text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {apiKeys.map((k, idx) => (
                      <tr key={idx} className="border-b border-gray-900 text-gray-300">
                        <td className="py-2.5 font-mono text-[10px] text-gray-400">{k.key_id}</td>
                        <td className="font-bold">{k.description}</td>
                        <td className="text-gray-500">{k.expires_at.split("T")[0]}</td>
                        <td className="text-right">
                          <button onClick={() => handleRevokeAPIKey(k.key_id)} className="px-2.5 py-1 text-[10px] font-bold bg-red-500/10 hover:bg-red-500/20 text-red-400 border border-red-500/25 rounded-md transition-all">Revoke</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Generate new API Key */}
              <form onSubmit={handleCreateAPIKey} className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4 border-t border-gray-800">
                <div className="md:col-span-2">
                  <label className="block text-[10px] font-bold text-gray-400 uppercase mb-1">Key Description</label>
                  <input type="text" placeholder="e.g. n8n workflow integration key" value={newKeyDesc} onChange={(e) => setNewKeyDesc(e.target.value)} className="w-full text-xs p-3 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                </div>
                <div className="flex items-end">
                  <button type="submit" className="w-full p-3 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold transition-all flex items-center justify-center gap-1.5">
                    <Plus className="w-3.5 h-3.5" /> Provision API Key
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Tab 4: Admin Panel */}
        {activeSubTab === "admin" && (
          <div className="space-y-6">
            {/* Stats row */}
            {adminStats && (
              <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                <div className="glass-card rounded-2xl p-4 border border-indigo-500/10">
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Total Platform Users</div>
                  <div className="text-xl font-extrabold text-white mt-0.5">{adminStats.total_users}</div>
                </div>
                <div className="glass-card rounded-2xl p-4 border border-indigo-500/10">
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Total Workspaces</div>
                  <div className="text-xl font-extrabold text-white mt-0.5">{adminStats.total_workspaces}</div>
                </div>
                <div className="glass-card rounded-2xl p-4 border border-indigo-500/10">
                  <div className="text-[10px] text-gray-500 uppercase font-bold">Revenue Generated</div>
                  <div className="text-xl font-extrabold text-emerald-400 mt-0.5">${adminStats.total_revenue_usd.toFixed(2)}</div>
                </div>
                <div className="glass-card rounded-2xl p-4 border border-indigo-500/10">
                  <div className="text-[10px] text-gray-500 uppercase font-bold">System Status</div>
                  <div className="text-xl font-extrabold text-indigo-400 mt-0.5 uppercase">{adminStats.system_health}</div>
                </div>
              </div>
            )}

            {/* Complete Users List table */}
            <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">All Registered Users List</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-gray-850 text-gray-500">
                      <th className="py-2">User ID</th>
                      <th>Username</th>
                      <th>Email</th>
                      <th>Subscription</th>
                      <th>Verified</th>
                    </tr>
                  </thead>
                  <tbody>
                    {adminUsers.map((u, idx) => (
                      <tr key={idx} className="border-b border-gray-900 text-gray-300">
                        <td className="py-2.5 font-mono text-[10px] text-gray-400">{u.user_id}</td>
                        <td className="font-bold">{u.username}</td>
                        <td>{u.email || "N/A"}</td>
                        <td className="uppercase font-mono text-[10px] text-indigo-400 font-bold">{u.plan}</td>
                        <td>
                          <span className={`px-2 py-0.5 rounded text-[9px] font-bold ${u.is_verified ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/25" : "bg-amber-500/10 text-amber-400 border border-amber-500/25"}`}>
                            {u.is_verified ? "VERIFIED" : "PENDING"}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
