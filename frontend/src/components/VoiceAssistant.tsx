"use client";

import React, { useState, useEffect } from "react";
import { Mic, MicOff, Volume2, Bot, Sparkles } from "lucide-react";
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
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1.0;
      utterance.pitch = 1.0;
      window.speechSynthesis.speak(utterance);
    }
  };

  const processVoiceCommand = async (command: string) => {
    setIsProcessing(true);
    setStatus(`Processing command: "${command}"...`);

    // Intent parser matching command to target AI Employee
    let targetEmployee = "ceo";
    const lower = command.toLowerCase();

    if (lower.includes("sprint") || lower.includes("manager")) targetEmployee = "manager";
    else if (lower.includes("research") || lower.includes("competitor")) targetEmployee = "research";
    else if (lower.includes("youtube") || lower.includes("views")) targetEmployee = "youtube";
    else if (lower.includes("script") || lower.includes("hook")) targetEmployee = "script";
    else if (lower.includes("thumbnail") || lower.includes("image")) targetEmployee = "thumbnail";
    else if (lower.includes("seo") || lower.includes("keyword")) targetEmployee = "seo";
    else if (lower.includes("marketing") || lower.includes("ad")) targetEmployee = "marketing";
    else if (lower.includes("finance") || lower.includes("budget") || lower.includes("cost")) targetEmployee = "finance";
    else if (lower.includes("sales") || lower.includes("lead")) targetEmployee = "sales";
    else if (lower.includes("hr") || lower.includes("employee")) targetEmployee = "hr";
    else if (lower.includes("support") || lower.includes("ticket")) targetEmployee = "support";

    try {
      const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
      const response = await axios.post(
        `${backendUrl}/api/v1/employees/${targetEmployee}/execute`,
        {
          task_id: `voice-${Date.now()}`,
          action: command,
          parameters: { source: "voice_assistant" },
        }
      );

      const resData = response.data;
      const summary =
        resData.output_data?.executive_summary ||
        resData.output_data?.resolution_summary ||
        `Task processed successfully by ${resData.employee_name}`;

      setStatus(`Complete: ${summary}`);
      speakResponse(summary);

      if (resData.status === "PENDING_APPROVAL" && onRequestConfirmation) {
        onRequestConfirmation(
          resData.action,
          `Action requires high-impact approval: ${summary}`
        );
      }

      if (onTaskExecuted) onTaskExecuted(resData);
    } catch (err: any) {
      console.error("Error executing voice task:", err);
      const errMsg = "Failed to communicate with AIOS core backend.";
      setStatus(errMsg);
      speakResponse(errMsg);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="glass-card rounded-2xl p-5 border border-indigo-500/30 flex flex-col md:flex-row items-center justify-between gap-4 shadow-xl">
      <div className="flex items-center gap-4">
        <div
          onClick={toggleListening}
          className={`p-4 rounded-2xl cursor-pointer transition-all duration-300 flex items-center justify-center ${
            isListening
              ? "bg-red-600 text-white pulse-active shadow-lg shadow-red-600/50"
              : "bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/30"
          }`}
        >
          {isListening ? <Mic className="w-7 h-7" /> : <MicOff className="w-7 h-7" />}
        </div>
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
            <Sparkles className="w-4 h-4 animate-spin" /> Processing AI Intent...
          </div>
        )}
        <button
          onClick={() => processVoiceCommand("Generate Daily Executive Briefing")}
          className="px-4 py-2 text-xs font-semibold text-indigo-300 bg-indigo-950/60 hover:bg-indigo-900/80 rounded-xl border border-indigo-500/30 transition flex items-center gap-1.5"
        >
          <Volume2 className="w-3.5 h-3.5" /> Sample Voice Command
        </button>
      </div>
    </div>
  );
};
