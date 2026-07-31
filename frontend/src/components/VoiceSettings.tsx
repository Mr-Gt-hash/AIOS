import React, { useState, useEffect } from "react";
import { Sliders, Volume2 } from "lucide-react";

interface VoiceSettingsProps {
  onSettingsChange?: (settings: { rate: number; pitch: number }) => void;
}

export const VoiceSettings: React.FC<VoiceSettingsProps> = ({ onSettingsChange }) => {
  const [rate, setRate] = useState(1.0);
  const [pitch, setPitch] = useState(1.0);
  const [voices, setVoices] = useState<string[]>([]);
  const [selectedVoice, setSelectedVoice] = useState("");

  useEffect(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      const loadVoices = () => {
        const available = window.speechSynthesis.getVoices().map(v => v.name);
        setVoices(available);
        if (available.length > 0 && !selectedVoice) {
          setSelectedVoice(available[0]);
        }
      };
      loadVoices();
      window.speechSynthesis.onvoiceschanged = loadVoices;
    }
  }, []);

  const handleRateChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseFloat(e.target.value);
    setRate(val);
    if (onSettingsChange) onSettingsChange({ rate: val, pitch });
  };

  const handlePitchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = parseFloat(e.target.value);
    setPitch(val);
    if (onSettingsChange) onSettingsChange({ rate, pitch: val });
  };

  return (
    <div className="glass-card rounded-2xl p-5 border border-gray-800 space-y-4">
      <div className="flex items-center gap-2 border-b border-gray-800 pb-3">
        <Sliders className="w-4 h-4 text-indigo-400" />
        <h4 className="text-xs font-bold text-white uppercase tracking-wider">Voice AI Settings Panel</h4>
      </div>

      <div className="space-y-3.5 text-xs text-gray-400">
        {/* Voice Select */}
        <div>
          <label className="block text-[10px] font-bold text-gray-500 uppercase mb-1.5">Synthesizer Voice</label>
          <select value={selectedVoice} onChange={(e) => setSelectedVoice(e.target.value)} className="w-full text-xs p-2 rounded-lg bg-gray-900 border border-gray-800 text-white outline-none focus:border-indigo-500">
            {voices.length === 0 ? (
              <option>Default System Voice</option>
            ) : (
              voices.slice(0, 10).map((v) => (
                <option key={v} value={v}>{v}</option>
              ))
            )}
          </select>
        </div>

        {/* Speed rate Slider */}
        <div>
          <div className="flex justify-between text-[10px] font-bold text-gray-500 uppercase mb-1">
            <span>Speech Speed Rate</span>
            <span className="font-mono text-indigo-400">{rate.toFixed(1)}x</span>
          </div>
          <input type="range" min="0.5" max="2.0" step="0.1" value={rate} onChange={handleRateChange} className="w-full accent-indigo-500 bg-gray-800" />
        </div>

        {/* Pitch Slider */}
        <div>
          <div className="flex justify-between text-[10px] font-bold text-gray-500 uppercase mb-1">
            <span>Pitch Scale</span>
            <span className="font-mono text-indigo-400">{pitch.toFixed(1)}</span>
          </div>
          <input type="range" min="0.5" max="1.5" step="0.1" value={pitch} onChange={handlePitchChange} className="w-full accent-indigo-500 bg-gray-800" />
        </div>
      </div>
    </div>
  );
};
