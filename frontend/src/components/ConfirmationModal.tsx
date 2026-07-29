"use client";

import React from "react";
import { AlertTriangle, CheckCircle, X } from "lucide-react";

interface ConfirmationModalProps {
  isOpen: boolean;
  title: string;
  description: string;
  riskLevel: "HIGH" | "CRITICAL" | string;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmationModal: React.FC<ConfirmationModalProps> = ({
  isOpen,
  title,
  description,
  riskLevel,
  onConfirm,
  onCancel,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-md p-4">
      <div className="glass-card max-w-md w-full rounded-2xl p-6 border border-red-500/30 shadow-2xl relative animate-in fade-in zoom-in duration-200">
        <button
          onClick={onCancel}
          className="absolute top-4 right-4 text-gray-400 hover:text-white"
        >
          <X className="w-5 h-5" />
        </button>

        <div className="flex items-center gap-3 mb-4">
          <div className="p-3 rounded-xl bg-red-500/20 text-red-400 border border-red-500/40">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <span className="text-xs font-bold tracking-wider text-red-400 uppercase px-2 py-0.5 rounded bg-red-500/10 border border-red-500/20">
              {riskLevel} RISK ACTION
            </span>
            <h3 className="text-xl font-bold text-white mt-1">{title}</h3>
          </div>
        </div>

        <p className="text-gray-300 text-sm mb-6 leading-relaxed">
          {description}
        </p>

        <div className="flex gap-3 justify-end">
          <button
            onClick={onCancel}
            className="px-4 py-2.5 rounded-xl text-sm font-semibold text-gray-300 bg-gray-800 hover:bg-gray-700 transition"
          >
            Cancel / Reject
          </button>
          <button
            onClick={onConfirm}
            className="px-4 py-2.5 rounded-xl text-sm font-semibold text-white bg-red-600 hover:bg-red-500 shadow-lg shadow-red-600/30 transition flex items-center gap-2"
          >
            <CheckCircle className="w-4 h-4" /> Approve Action
          </button>
        </div>
      </div>
    </div>
  );
};
