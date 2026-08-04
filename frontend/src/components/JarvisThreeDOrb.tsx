import React, { useEffect, useRef, useState } from "react";
import { Sparkles, Activity, Play, Volume2, Shield, Eye } from "lucide-react";

export const JarvisThreeDOrb: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isActive, setIsActive] = useState(false);
  const [showHUD, setShowHUD] = useState(true);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationId: number;
    let width = (canvas.width = 380);
    let height = (canvas.height = 380);

    // Mouse interactive coordinates
    let mouseX = 0;
    let mouseY = 0;
    let targetMouseX = 0;
    let targetMouseY = 0;

    const handleMouseMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      targetMouseX = (e.clientX - rect.left - width / 2) * 0.25;
      targetMouseY = (e.clientY - rect.top - height / 2) * 0.25;
    };

    canvas.addEventListener("mousemove", handleMouseMove);

    // 3D Point coordinate projection system
    interface Point3D {
      x: number;
      y: number;
      z: number;
      baseX: number;
      baseY: number;
      baseZ: number;
    }

    const numPoints = 160;
    const points: Point3D[] = [];
    const phi = Math.PI * (3 - Math.sqrt(5)); // Golden angle spiral

    for (let i = 0; i < numPoints; i++) {
      const y = 1 - (i / (numPoints - 1)) * 2;
      const radius = Math.sqrt(1 - y * y);
      const theta = phi * i;

      const x = Math.cos(theta) * radius;
      const z = Math.sin(theta) * radius;

      points.push({
        x: x * 80,
        y: y * 80,
        z: z * 80,
        baseX: x * 80,
        baseY: y * 80,
        baseZ: z * 80
      });
    }

    let angleX = 0;
    let angleY = 0;
    let pulseTime = 0;

    const project3D = (x: number, y: number, z: number) => {
      // Apply rotation matrices based on current angleX & angleY + mouse displacement
      const radX = angleX + mouseY * 0.005;
      const radY = angleY + mouseX * 0.005;

      // Rotate Y
      const cosY = Math.cos(radY), sinY = Math.sin(radY);
      const x1 = x * cosY - z * sinY;
      const z1 = x * sinY + z * cosY;

      // Rotate X
      const cosX = Math.cos(radX), sinX = Math.sin(radX);
      const y2 = y * cosX - z1 * sinX;
      const z2 = y * sinX + z1 * cosX;

      const cameraDistance = 250;
      const scale = cameraDistance / (cameraDistance + z2);
      return {
        x: width / 2 + x1 * scale,
        y: height / 2 + y2 * scale,
        scale: scale,
        z: z2
      };
    };

    const render = () => {
      // Translucent trace background for neon trails
      ctx.fillStyle = "rgba(4, 7, 16, 0.22)";
      ctx.fillRect(0, 0, width, height);

      // Smooth mouse tracking interpolation
      mouseX += (targetMouseX - mouseX) * 0.08;
      mouseY += (targetMouseY - mouseY) * 0.08;

      pulseTime += isActive ? 0.15 : 0.05;
      angleY += isActive ? 0.025 : 0.006;
      angleX += isActive ? 0.012 : 0.003;

      // 1. Draw outer high-tech HUD orbits and coordinate panels
      if (showHUD) {
        ctx.shadowBlur = 0;
        ctx.lineWidth = 1;

        // HUD Outer rotating rings (dash-segmented)
        ctx.strokeStyle = isActive ? "rgba(6, 182, 212, 0.15)" : "rgba(99, 102, 241, 0.1)";
        ctx.beginPath();
        ctx.arc(width / 2, height / 2, 135, 0, Math.PI * 2);
        ctx.stroke();

        ctx.strokeStyle = isActive ? "rgba(6, 182, 212, 0.3)" : "rgba(99, 102, 241, 0.2)";
        ctx.setLineDash([5, 15]);
        ctx.beginPath();
        ctx.arc(width / 2, height / 2, 125, pulseTime * 0.1, pulseTime * 0.1 + Math.PI * 2);
        ctx.stroke();
        ctx.setLineDash([]);

        // Reverse rotating dash ring
        ctx.strokeStyle = isActive ? "rgba(168, 85, 247, 0.3)" : "rgba(168, 85, 247, 0.15)";
        ctx.setLineDash([40, 45]);
        ctx.beginPath();
        ctx.arc(width / 2, height / 2, 115, -pulseTime * 0.08, -pulseTime * 0.08 + Math.PI * 2);
        ctx.stroke();
        ctx.setLineDash([]);

        // Grid scanner alignment crosshairs
        ctx.strokeStyle = "rgba(255, 255, 255, 0.03)";
        ctx.beginPath();
        ctx.moveTo(width / 2 - 145, height / 2);
        ctx.lineTo(width / 2 + 145, height / 2);
        ctx.moveTo(width / 2, height / 2 - 145);
        ctx.lineTo(width / 2, height / 2 + 145);
        ctx.stroke();

        // 3D Axis floating data markers
        const axes = [
          { x: 130, y: 0, z: 0, text: "X-AXIS" },
          { x: 0, y: 130, z: 0, text: "Y-AXIS" },
          { x: 0, y: 0, z: 130, text: "Z-VOLT" }
        ];
        
        ctx.font = "8px monospace";
        ctx.fillStyle = isActive ? "rgba(6, 182, 212, 0.45)" : "rgba(99, 102, 241, 0.35)";
        axes.forEach((axis) => {
          const proj = project3D(axis.x, axis.y, axis.z);
          ctx.beginPath();
          ctx.arc(proj.x, proj.y, 2, 0, Math.PI * 2);
          ctx.fill();
          ctx.fillText(axis.text, proj.x + 5, proj.y + 3);
        });

        // Glowing HUD radar frequency bars (under sphere)
        const bars = 18;
        for (let i = 0; i < bars; i++) {
          const angle = (i / bars) * Math.PI * 2;
          const val = 100 + Math.sin(pulseTime + i) * (isActive ? 25 : 6);
          const px = Math.cos(angle) * val;
          const py = Math.sin(angle) * val;
          const proj = project3D(px, py, 0);

          ctx.strokeStyle = isActive ? "rgba(6, 182, 212, 0.2)" : "rgba(99, 102, 241, 0.08)";
          ctx.beginPath();
          ctx.moveTo(width / 2, height / 2);
          ctx.lineTo(proj.x, proj.y);
          ctx.stroke();
        }
      }

      // 2. Render Core 3D Hologram point sphere
      points.forEach((point) => {
        // Project points and apply wave oscillations to simulate audio brainwave streams
        const wave = Math.sin(pulseTime * 1.5 + (point.baseY * 0.06)) * (isActive ? 16 : 3.5);
        const scaleFactor = 1 + wave / 100;

        const proj = project3D(
          point.baseX * scaleFactor,
          point.baseY * scaleFactor,
          point.baseZ * scaleFactor
        );

        const depthAlpha = Math.max(0.1, (proj.z + 120) / 240);
        ctx.fillStyle = isActive
          ? `rgba(6, 182, 212, ${depthAlpha * 0.95})` // Cyan
          : `rgba(99, 102, 241, ${depthAlpha * 0.85})`; // Indigo

        ctx.shadowBlur = isActive ? 15 : 6;
        ctx.shadowColor = isActive ? "rgba(6, 182, 212, 0.5)" : "rgba(99, 102, 241, 0.3)";

        ctx.beginPath();
        ctx.arc(proj.x, proj.y, Math.max(1, 2.5 * proj.scale), 0, Math.PI * 2);
        ctx.fill();
      });

      // 3. Audio frequency spectrum wave (rendered at the bottom)
      if (isActive) {
        ctx.shadowBlur = 10;
        ctx.shadowColor = "rgba(6, 182, 212, 0.4)";
        ctx.strokeStyle = "rgba(6, 182, 212, 0.7)";
        ctx.lineWidth = 1.5;

        ctx.beginPath();
        for (let x = 30; x < width - 30; x++) {
          const y = height - 35 + Math.sin(x * 0.09 + pulseTime * 2) * 8 * Math.sin(x * 0.015);
          if (x === 30) ctx.moveTo(x, y);
          else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }

      ctx.shadowBlur = 0;
      animationId = requestAnimationFrame(render);
    };

    render();

    return () => {
      canvas.removeEventListener("mousemove", handleMouseMove);
      cancelAnimationFrame(animationId);
    };
  }, [isActive, showHUD]);

  return (
    <div className="flex flex-col items-center justify-center space-y-4">
      {/* 3D Holo Orb Viewport */}
      <div className="relative group">
        {/* Neon back glow rings */}
        <div className={`absolute -inset-1.5 rounded-full bg-gradient-to-tr ${isActive ? 'from-cyan-500 via-indigo-500 to-purple-500 blur-3xl opacity-35' : 'from-indigo-600 to-purple-600 blur-2xl opacity-15'} transition-all duration-700 pointer-events-none`} />
        
        <div className="relative rounded-3xl border border-gray-800/80 bg-gray-950/70 overflow-hidden flex items-center justify-center p-3">
          <canvas ref={canvasRef} className="w-[360px] h-[360px] cursor-crosshair" onClick={() => setIsActive(!isActive)} />
          
          {/* Data-stream floating corners overlay */}
          <div className="absolute top-4 left-4 font-mono text-[9px] text-gray-500 space-y-0.5 pointer-events-none select-none text-left">
            <div>SYS.LOC: 0x47B01</div>
            <div>AIOS_SYS_ENG: ONLINE</div>
            <div>CONCURRENCY: 12_AGENTS</div>
          </div>
          
          <div className="absolute top-4 right-4 font-mono text-[9px] text-gray-500 space-y-0.5 pointer-events-none select-none text-right">
            <div>GATEWAY_SPEED: 0ms</div>
            <div>V_PITCH: 1.0</div>
            <div>RATE_LIMITER: ACTIVE</div>
          </div>

          {/* Active indicator */}
          <div className="absolute bottom-4 flex items-center gap-1.5 bg-gray-900/60 px-3 py-1 rounded-full border border-gray-850">
            <span className={`w-1.5 h-1.5 rounded-full ${isActive ? 'bg-cyan-400 animate-ping' : 'bg-indigo-500'}`} />
            <span className="text-[9px] uppercase tracking-widest font-mono text-gray-400 font-bold">
              {isActive ? 'Jarvis AI: Chaining Active' : 'Jarvis AI: Standby'}
            </span>
          </div>
        </div>
      </div>

      {/* Controller Buttons */}
      <div className="flex items-center gap-3">
        <button onClick={() => setIsActive(!isActive)} className={`px-4 py-2.5 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${isActive ? 'bg-cyan-500 text-black shadow-lg shadow-cyan-500/25' : 'bg-indigo-600 hover:bg-indigo-500 text-white'}`}>
          {isActive ? <Volume2 className="w-4 h-4 animate-bounce" /> : <Play className="w-4 h-4" />}
          {isActive ? "Pulse active" : "Test Hologram Pulse"}
        </button>
        <button onClick={() => setShowHUD(!showHUD)} className={`p-2.5 rounded-xl border transition-all text-xs font-bold flex items-center gap-2 ${showHUD ? 'bg-gray-900 border-indigo-500/40 text-indigo-400' : 'bg-gray-900/40 border-gray-800 text-gray-500'}`}>
          <Eye className="w-4 h-4" /> HUD Overlays
        </button>
      </div>
    </div>
  );
};
