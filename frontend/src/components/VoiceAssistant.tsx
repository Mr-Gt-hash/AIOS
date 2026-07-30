"use client";

import React, { useState, useEffect } from "react";
import { Mic, MicOff, Volume2, Bot, Sparkles, MessageSquare } from "lucide-react";
import axios from "axios";

interface VoiceAssistantProps {
  onTaskExecuted?: (result: any) => void;
  onRequestConfirmation?: (action: string, details: string) => void;
}

export const VoiceAssistant: React.FC<VoiceAssistantProps> = ({
  onTaskExecuted,
  onRequestConfirmation,
}) => {
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [status, setStatus] = useState("Idle. Click mic to speak command.");
  const [isProcessing, setIsProcessing] = useState(false);
  
  // Conversation History state
  const [history, setHistory] = useState<Array<{ sender: "user" | "ai"; text: string }>>([
    { sender: "ai", text: "AIOS Voice Assistant MVP online. How can I help you today?" }
  ]);

  useEffect(() => {
    // Check Web Speech API availability
    if (!("webkitSpeechRecognition" in window) && !("SpeechRecognition" in window)) {
      setStatus("Speech Recognition API not supported in this browser.");
    }
  }, []);

  const toggleListening = () => {
    if (isListening) {
      setIsListening(false);
      setStatus("Voice assistant paused.");
      return;
    }

    const SpeechRecognition =
      (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setStatus("Speech Recognition unavailable.");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onstart = () => {
      setIsListening(true);
      setStatus("Listening for voice commands...");
    };

    recognition.onresult = (event: any) => {
      const current = event.resultIndex;
      const text = event.results[current][0].transcript;
      setTranscript(text);
    };

    recognition.onerror = (event: any) => {
      console.error("Voice recognition error", event);
      setIsListening(false);
      setStatus(`Error: ${event.error}`);
    };

    recognition.onend = () => {
      setIsListening(false);
      if (transcript.trim()) {
        processVoiceCommand(transcript);
      }
    };

    recognition.start();
  };

  const speakResponse = (text: string) => {
    if ("speechSynthesis" in window) {
      // Cancel active speaking to avoid overlap
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      window.speechSynthesis.speak(utterance);
    }
  };

  const processVoiceCommand = async (command: string) => {
    setIsProcessing(true);
    setStatus(`Processing command: "${command}"...`);
    setHistory(prev => [...prev, { sender: "user", text: command }]);

    try {
      const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      
      // 1. Manager AI Parser: intent classification & target resolution
      const parseRes = await axios.post(`${backendUrl}/api/v2/manager/parse`, { query: command });
      const parsedTask = parseRes.data;
      
      // 2. Dispatch Task
      const dispatchRes = await axios.post(`${backendUrl}/api/v2/manager/dispatch`, {
        target_employee: parsedTask.target_employee,
        action: parsedTask.action,
        parameters: parsedTask.parameters,
        priority: parsedTask.priority
      });
      
      const resData = dispatchRes.data;
      const summary =
        resData.output_data?.executive_summary ||
        resData.output_data?.summary ||
        `Task executed by ${resData.employee_name}. Action: ${resData.action || parsedTask.action}`;

      setStatus(`Complete: ${summary}`);
      setHistory(prev => [...prev, { sender: "ai", text: summary }]);
      speakResponse(summary);

      if (resData.status === "PENDING_APPROVAL" && onRequestConfirmation) {
        onRequestConfirmation(
          parsedTask.action,
          `Action requires high-impact approval: ${summary}`
        );
      }

      if (onTaskExecuted) onTaskExecuted(resData);
    } catch (err: any) {
      console.error("Error executing voice task:", err);
      const errMsg = "Failed to communicate with AIOS core backend.";
      setStatus(errMsg);
      setHistory(prev => [...prev, { sender: "ai", text: errMsg }]);
      speakResponse(errMsg);
    } finally {
      setIsProcessing(false);
      setTranscript("");
    }
  };

  return (
    <div className="space-y-4">
      {/* Voice Trigger Bar */}
      <div className="glass-card rounded-2xl p-5 border border-indigo-500/30 flex flex-col md:flex-row items-center justify-between gap-4 shadow-xl">
        <div className="flex items-center gap-4">
          <button
            onClick={toggleListening}
            className={`p-4 rounded-2xl cursor-pointer transition-all duration-300 flex items-center justify-center ${
              isListening
                ? "bg-red-600 text-white pulse-active shadow-lg shadow-red-600/50"
                : "bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/30"
            }`}
          >
            {isListening ? <Mic className="w-7 h-7" /> : <MicOff className="w-7 h-7" />}
          </button>
          <div>
            <div className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-indigo-400" />
              <h3 className="text-sm font-bold text-gray-200 uppercase tracking-wider">
                AIOS Voice Assistant
              </h3>
              <span className="flex h-2 w-2 relative">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
              </span>
            </div>
            <p className="text-sm text-gray-300 mt-1 font-medium">
              {transcript || status}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          {isProcessing && (
            <div className="flex items-center gap-2 text-indigo-400 text-xs font-semibold px-3 py-1.5 rounded-lg bg-indigo-500/10 border border-indigo-500/20">
              <Sparkles className="w-4 h-4 animate-spin" /> Routing via Manager AI...
            </div>
          )}
          <button
            onClick={() => processVoiceCommand("Generate cybersecurity alert")}
            className="px-4 py-2 text-xs font-semibold text-indigo-300 bg-indigo-950/60 hover:bg-indigo-900/80 rounded-xl border border-indigo-500/30 transition flex items-center gap-1.5"
          >
            <Volume2 className="w-3.5 h-3.5" /> Sample Voice Command
          </button>
        </div>
      </div>

      {/* Conversation History Log Panel */}
      <div className="glass-card rounded-2xl p-5 border border-gray-800">
        <div className="flex items-center gap-2 mb-3">
          <MessageSquare className="w-4 h-4 text-indigo-400" />
          <h4 className="text-xs font-bold text-gray-400 uppercase tracking-wider">Voice Conversation Stream</h4>
        </div>
        <div className="space-y-3 max-h-48 overflow-y-auto">
          {history.map((chat, idx) => (
            <div key={idx} className={`flex ${chat.sender === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`p-3 rounded-xl max-w-lg text-xs leading-relaxed ${
                chat.sender === "user" 
                  ? "bg-indigo-600 text-white rounded-br-none" 
                  : "bg-gray-900/80 border border-gray-800 text-gray-300 rounded-bl-none"
              }`}>
                {chat.text}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
