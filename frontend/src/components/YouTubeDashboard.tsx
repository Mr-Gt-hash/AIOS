import React, { useState, useEffect } from "react";
import { Tv, Video, Play, Calendar, BarChart2, CheckCircle, Plus, Eye, Share2, Award, Zap, Compass, Edit3 } from "lucide-react";
import axios from "axios";

interface YouTubeDashboardProps {
  backendUrl: string;
}

export const YouTubeDashboard: React.FC<YouTubeDashboardProps> = ({ backendUrl }) => {
  const [authToken, setAuthToken] = useState("");
  const [activePanel, setActivePanel] = useState<"channels" | "studio" | "publish" | "analytics">("channels");

  // State data
  const [workspaces, setWorkspaces] = useState<any[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState("");

  const [channels, setChannels] = useState<any[]>([]);
  const [selectedChannelId, setSelectedChannelId] = useState("");
  const [videos, setVideos] = useState<any[]>([]);
  const [selectedVideoId, setSelectedVideoId] = useState("");

  // Video Project forms
  const [newVideoForm, setNewVideoForm] = useState({ title: "", idea: "" });
  const [scheduleForm, setScheduleForm] = useState({ scheduled_time: "" });

  // Analytics states
  const [analytics, setAnalytics] = useState<any>(null);

  // Loading/Busy flags
  const [isGenerating, setIsGenerating] = useState(false);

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
      loadChannels();
    }
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (selectedChannelId) {
      loadVideos(selectedChannelId);
      loadAnalytics(selectedChannelId);
    }
  }, [selectedChannelId]);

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

  const loadChannels = async () => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/youtube/channels?workspace_id=${selectedWorkspaceId}`, getHeaders());
      setChannels(res.data.channels);
      if (res.data.channels.length > 0) {
        setSelectedChannelId(res.data.channels[0].channel_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadVideos = async (chanId: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/youtube/videos?channel_id=${chanId}`, getHeaders());
      setVideos(res.data.videos);
      if (res.data.videos.length > 0 && !selectedVideoId) {
        setSelectedVideoId(res.data.videos[0].video_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const loadAnalytics = async (chanId: string) => {
    try {
      const res = await axios.get(`${backendUrl}/api/v2/youtube/analytics?channel_id=${chanId}`, getHeaders());
      setAnalytics(res.data.analytics);
    } catch (err) {
      console.error(err);
    }
  };

  const handleConnectChannel = async () => {
    const title = prompt("Enter YouTube Channel Name:");
    if (!title) return;
    try {
      await axios.post(`${backendUrl}/api/v2/youtube/channels`, {
        workspace_id: selectedWorkspaceId,
        title: title
      }, getHeaders());
      loadChannels();
      alert(`Successfully authorized OAuth connection to Channel: ${title}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleCreateVideo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newVideoForm.title.trim()) return;
    try {
      await axios.post(`${backendUrl}/api/v2/youtube/videos`, {
        channel_id: selectedChannelId,
        title: newVideoForm.title,
        idea: newVideoForm.idea
      }, getHeaders());
      setNewVideoForm({ title: "", idea: "" });
      loadVideos(selectedChannelId);
      alert("New video project created in Content Studio!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const handleGenerateAssets = async (vidId: string) => {
    setIsGenerating(true);
    try {
      await axios.post(`${backendUrl}/api/v2/youtube/videos/${vidId}/generate`, {}, getHeaders());
      loadVideos(selectedChannelId);
      alert("AI Content Studio successfully generated optimized keywords, titles, full scripts, and thumbnail Prompts!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleScheduleUpload = async (vidId: string) => {
    if (!scheduleForm.scheduled_time) return;
    try {
      await axios.post(`${backendUrl}/api/v2/youtube/videos/${vidId}/schedule`, {
        scheduled_time: scheduleForm.scheduled_time
      }, getHeaders());
      setScheduleForm({ scheduled_time: "" });
      loadVideos(selectedChannelId);
      alert("Video upload project scheduled!");
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  const triggerPublishingCron = async () => {
    try {
      const res = await axios.post(`${backendUrl}/api/v2/youtube/publish-cron`, {}, getHeaders());
      loadVideos(selectedChannelId);
      loadAnalytics(selectedChannelId);
      alert(`Auto-publishing Cron complete! Published ${res.data.published_count} scheduled videos.`);
    } catch (err: any) {
      alert(err.response?.data?.detail || err.message);
    }
  };

  // Get active video selected object
  const activeVideoObj = videos.find(v => v.video_id === selectedVideoId);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
      {/* Sidebar selection panels */}
      <div className="lg:col-span-1 space-y-3">
        <div className="glass-card rounded-2xl p-4 border border-indigo-500/10 space-y-2">
          
          {/* Workspace & Channel Selection */}
          <div className="space-y-3 mb-4 border-b border-gray-800 pb-4">
            <div>
              <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Workspace</label>
              <select value={selectedWorkspaceId} onChange={(e) => setSelectedWorkspaceId(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                {workspaces.map((w) => (
                  <option key={w.workspace_id} value={w.workspace_id}>{w.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-[9px] font-bold text-gray-500 uppercase mb-1">Target Channel</label>
              <select value={selectedChannelId} onChange={(e) => setSelectedChannelId(e.target.value)} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
                {channels.map((c) => (
                  <option key={c.channel_id} value={c.channel_id}>{c.title}</option>
                ))}
              </select>
            </div>
          </div>

          <button onClick={() => setActivePanel("channels")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "channels" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Tv className="w-4 h-4" /> Connected Channels ({channels.length})
          </button>
          <button onClick={() => setActivePanel("studio")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "studio" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Compass className="w-4 h-4" /> AI Content Studio
          </button>
          <button onClick={() => setActivePanel("publish")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "publish" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <Calendar className="w-4 h-4" /> Publish & Scheduling
          </button>
          <button onClick={() => setActivePanel("analytics")} className={`w-full p-3 rounded-xl text-xs font-bold text-left transition-all flex items-center gap-2.5 ${activePanel === "analytics" ? "bg-indigo-600/15 text-indigo-400 border border-indigo-500/20" : "text-gray-400 hover:text-gray-200"}`}>
            <BarChart2 className="w-4 h-4" /> Performance Analytics
          </button>
        </div>
      </div>

      {/* Main Studio Display Area */}
      <div className="lg:col-span-3 space-y-6">
        
        {/* Panel 1: Channels listing panel */}
        {activePanel === "channels" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Connected YouTube Channels</h3>
              <button onClick={handleConnectChannel} className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all flex items-center gap-1.5"><Plus className="w-4 h-4" /> Connect Channel (OAuth)</button>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {channels.map((chan) => (
                <div key={chan.channel_id} className="p-4 rounded-xl bg-gray-900 border border-gray-850 flex items-center gap-4">
                  <img src={chan.thumbnail_url} className="w-12 h-12 rounded-full border border-indigo-500/20" alt="" />
                  <div>
                    <h4 className="text-xs font-bold text-white">{chan.title}</h4>
                    <p className="text-[9px] text-gray-500 font-mono mt-0.5">ID: {chan.channel_id}</p>
                    <span className="text-[8px] font-bold text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded mt-1.5 inline-block">{chan.status}</span>
                  </div>
                </div>
              ))}
              {channels.length === 0 && (
                <div className="md:col-span-2 text-center text-xs text-gray-500 py-12">No channels connected. Click the OAuth button above to simulate connection.</div>
              )}
            </div>
          </div>
        )}

        {/* Panel 2: AI Content Studio Workspace */}
        {activePanel === "studio" && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Create Project / Select Project Card */}
            <div className="lg:col-span-1 space-y-4">
              <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-3">
                <h4 className="text-[10px] font-bold text-white uppercase tracking-wider flex items-center gap-1.5"><Video className="w-4 h-4 text-indigo-400" /> New Video Idea</h4>
                <form onSubmit={handleCreateVideo} className="space-y-3">
                  <input type="text" placeholder="Target Topic / Title" value={newVideoForm.title} onChange={(e) => setNewVideoForm({ ...newVideoForm, title: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500" required />
                  <textarea placeholder="Outline concept instructions..." value={newVideoForm.idea} onChange={(e) => setNewVideoForm({ ...newVideoForm, idea: e.target.value })} className="w-full text-xs p-2.5 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500 min-h-[80px]" />
                  <button type="submit" className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all">Create Project</button>
                </form>
              </div>

              <div className="glass-card rounded-2xl p-5 border border-indigo-500/10 space-y-2">
                <h4 className="text-[10px] font-bold text-gray-400 uppercase border-b border-gray-800 pb-2">Select Project</h4>
                <div className="space-y-2 max-h-[220px] overflow-y-auto pr-1">
                  {videos.map((v) => (
                    <button key={v.video_id} onClick={() => setSelectedVideoId(v.video_id)} className={`w-full text-left p-3 rounded-lg bg-gray-900 border transition-all block space-y-1 ${selectedVideoId === v.video_id ? "border-indigo-500" : "border-gray-850"}`}>
                      <div className="text-xs font-bold text-white truncate">{v.title}</div>
                      <div className="flex justify-between items-center text-[9px] text-gray-500 mt-1">
                        <span>{v.status}</span>
                        <span>{v.created_at.split("T")[0]}</span>
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Display compiled assets details panel */}
            <div className="lg:col-span-2 glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
              {activeVideoObj ? (
                <div className="space-y-6">
                  <div className="flex justify-between items-start border-b border-gray-800 pb-3">
                    <div>
                      <h3 className="text-xs font-bold text-white uppercase tracking-wider">{activeVideoObj.title}</h3>
                      <p className="text-[9px] text-gray-500 font-mono mt-1">Status: {activeVideoObj.status} | Project ID: {activeVideoObj.video_id}</p>
                    </div>
                    {activeVideoObj.status === "IDEA" && (
                      <button onClick={() => handleGenerateAssets(activeVideoObj.video_id)} disabled={isGenerating} className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all disabled:opacity-50">
                        {isGenerating ? "Synthesizing AI Roster..." : "Generate AI Assets"}
                      </button>
                    )}
                  </div>

                  {activeVideoObj.status !== "IDEA" ? (
                    <div className="space-y-4 text-xs">
                      <div className="p-3.5 rounded-xl bg-gray-950 border border-gray-900 space-y-1.5">
                        <div className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider flex items-center gap-1.5"><Edit3 className="w-3.5 h-3.5 text-indigo-400" /> Compiled Video Script</div>
                        <p className="text-gray-300 leading-relaxed max-h-[150px] overflow-y-auto pr-1">{activeVideoObj.script}</p>
                      </div>

                      <div className="p-3.5 rounded-xl bg-gray-950 border border-gray-900 space-y-1.5">
                        <div className="text-[10px] font-bold text-indigo-400 uppercase tracking-wider flex items-center gap-1.5"><Zap className="w-3.5 h-3.5 text-indigo-400" /> Midjourney Thumbnail Prompt</div>
                        <p className="text-gray-300 font-mono text-[11px] leading-relaxed">{activeVideoObj.thumbnail_prompt}</p>
                      </div>

                      <div className="grid grid-cols-2 gap-4">
                        <div className="p-3 rounded-lg bg-gray-900 border border-gray-850">
                          <span className="block text-[9px] text-gray-500 uppercase">Voiceover Track</span>
                          <span className="text-xs font-bold text-white mt-1 block truncate">{activeVideoObj.voiceover_url}</span>
                        </div>
                        <div className="p-3 rounded-lg bg-gray-900 border border-gray-850">
                          <span className="block text-[9px] text-gray-500 uppercase">Simulated MP4 Stream URL</span>
                          <span className="text-xs font-bold text-white mt-1 block truncate">{activeVideoObj.video_url}</span>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="text-center text-xs text-gray-500 py-16">Click "Generate AI Assets" to launch the AI Studio pipeline (Topic analysis keywords via YouTube AI, Scriptwriting via Script AI, and Design prompts via Thumbnail AI).</div>
                  )}
                </div>
              ) : (
                <div className="text-center text-xs text-gray-500 py-24">Select a video project card from the left panel list.</div>
              )}
            </div>
          </div>
        )}

        {/* Panel 3: Publishing & Scheduling Systems */}
        {activePanel === "publish" && (
          <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-6">
            <div className="flex justify-between items-center border-b border-gray-800 pb-3">
              <h3 className="text-xs font-bold text-white uppercase tracking-wider">Auto-Publish Scheduling queue</h3>
              <button onClick={triggerPublishingCron} className="px-4 py-2 bg-indigo-600/20 hover:bg-indigo-600 border border-indigo-500/20 text-indigo-300 hover:text-white text-xs font-bold rounded-lg transition-all"><Play className="w-4 h-4 inline-block mr-1" /> Force Publishing Cron</button>
            </div>

            <div className="space-y-4">
              {videos.filter(v => v.status === "GENERATED" || v.status === "SCHEDULED" || v.status === "PUBLISHED").map((v) => (
                <div key={v.video_id} className="p-4 rounded-xl bg-gray-900 border border-gray-850 flex items-center justify-between gap-4">
                  <div>
                    <h4 className="text-xs font-bold text-white">{v.title}</h4>
                    <p className="text-[9px] text-gray-500 mt-1 font-mono">ID: {v.video_id} | Status: <strong className="text-indigo-400">{v.status}</strong></p>
                    {v.scheduled_time && (
                      <p className="text-[9px] text-emerald-400 font-mono mt-0.5">Scheduled for: {v.scheduled_time}</p>
                    )}
                  </div>
                  
                  {v.status === "GENERATED" && (
                    <div className="flex gap-2">
                      <input type="datetime-local" onChange={(e) => setScheduleForm({ scheduled_time: e.target.value })} className="text-xs p-2 rounded-lg bg-gray-950 border border-gray-800 text-white outline-none focus:border-indigo-500" />
                      <button onClick={() => handleScheduleUpload(v.video_id)} className="px-3.5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-lg transition-all">Schedule</button>
                    </div>
                  )}
                </div>
              ))}
              {videos.length === 0 && (
                <div className="text-center text-xs text-gray-500 py-12">No video projects are compiled yet. Go to AI Content Studio to generate assets.</div>
              )}
            </div>
          </div>
        )}

        {/* Panel 4: Performance Analytics widgets */}
        {activePanel === "analytics" && (
          <div className="space-y-6">
            {/* KPI Cards row */}
            {analytics ? (
              <div className="space-y-6">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                    <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">Total Views</span>
                    <span className="text-lg font-extrabold text-white mt-1 block">{analytics.total_views.toLocaleString()}</span>
                  </div>
                  <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                    <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">Watch Time (h)</span>
                    <span className="text-lg font-extrabold text-white mt-1 block">{analytics.total_watch_time}h</span>
                  </div>
                  <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                    <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">Average CTR %</span>
                    <span className="text-lg font-extrabold text-white mt-1 block">{analytics.avg_ctr}%</span>
                  </div>
                  <div className="p-4 rounded-xl bg-gray-900 border border-indigo-500/10">
                    <span className="block text-[9px] text-gray-500 uppercase font-mono font-bold">Subscribers</span>
                    <span className="text-lg font-extrabold text-white mt-1 block">+{analytics.total_subscribers}</span>
                  </div>
                </div>

                {/* Trend Chart widget */}
                <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 space-y-4">
                  <h4 className="text-xs font-bold text-white uppercase tracking-wider border-b border-gray-800 pb-2 flex items-center gap-1.5"><BarChart2 className="w-4 h-4 text-indigo-400" /> Channel Monthly Growth Trend</h4>
                  <div className="p-4 rounded-xl bg-gray-950 border border-gray-900 space-y-4">
                    {analytics.trend.map((tr: any, idx: number) => (
                      <div key={idx} className="space-y-1.5">
                        <div className="flex justify-between text-[10px] text-gray-400 font-mono">
                          <span>{tr.month}</span>
                          <span>{tr.views.toLocaleString()} views</span>
                        </div>
                        <div className="w-full h-2.5 bg-gray-900 rounded-full overflow-hidden">
                          <div className="h-full bg-gradient-to-r from-indigo-500 to-indigo-600" style={{ width: `${Math.min(100, (tr.views / 200000) * 100)}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="glass-card rounded-2xl p-6 border border-indigo-500/10 text-center text-xs text-gray-500 py-16">No published videos yet. Connect channel, create video, schedule, and run auto-publishing cron to trigger performance analytics aggregates.</div>
            )}
          </div>
        )}

      </div>
    </div>
  );
};
