import React, { useEffect, useRef, useState } from "react";
import { Sparkles, Activity, Play, Volume2 } from "lucide-react";

export const JarvisThreeDOrb: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [isActive, setIsActive] = useState(false);
  const [rotationSpeed, setRotationSpeed] = useState(0.008);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationId: number;
    let width = (canvas.width = 320);
    let height = (canvas.height = 320);

    // Generate 3D sphere points using Fibonacci spiral distribution
    interface Point3D {
      x: number;
      y: number;
      z: number;
      baseX: number;
      baseY: number;
      baseZ: number;
    }

    const numPoints = 140;
    const points: Point3D[] = [];
    const phi = Math.PI * (3 - Math.sqrt(5)); // Golden angle

    for (let i = 0; i < numPoints; i++) {
      const y = 1 - (i / (numPoints - 1)) * 2; // y goes from 1 to -1
      const radius = Math.sqrt(1 - y * y); // radius at y
      const theta = phi * i; // golden angle increment

      const x = Math.cos(theta) * radius;
      const z = Math.sin(theta) * radius;

      points.push({
        x: x * 90,
        y: y * 90,
        z: z * 90,
        baseX: x * 90,
        baseY: y * 90,
        baseZ: z * 90
      });
    }

    let angleX = 0.01;
    let angleY = 0.01;
    let pulseTime = 0;

    const render = () => {
      // Clear with slight transparency for a neon trailing effect
      ctx.fillStyle = "rgba(10, 15, 30, 0.15)";
      ctx.fillRect(0, 0, width, height);

      pulseTime += isActive ? 0.12 : 0.04;
      
      // Update rotation speed smooth easing
      const targetSpeed = isActive ? 0.035 : 0.008;
      angleY += (targetSpeed - (angleY - angleY)) * 0.05;

      // Draw outer glowing halo rings
      ctx.shadowBlur = 20;
      ctx.shadowColor = isActive ? "rgba(6, 182, 212, 0.4)" : "rgba(99, 102, 241, 0.25)";
      ctx.strokeStyle = isActive ? "rgba(6, 182, 212, 0.15)" : "rgba(99, 102, 241, 0.1)";
      ctx.lineWidth = 1;
      
      ctx.beginPath();
      ctx.arc(width / 2, height / 2, 110 + Math.sin(pulseTime * 0.5) * 4, 0, Math.PI * 2);
      ctx.stroke();

      // Project and render 3D points
      points.forEach((point) => {
        // Rotate point around Y axis
        let cosY = Math.cos(angleY), sinY = Math.sin(angleY);
        let x1 = point.x * cosY - point.z * sinY;
        let z1 = point.x * sinY + point.z * cosY;

        // Rotate point around X axis
        let cosX = Math.cos(angleX), sinX = Math.sin(angleX);
        let y2 = point.y * cosX - z1 * sinX;
        let z2 = point.y * sinX + z1 * cosX;

        // Apply a breathing pulse / audio oscillation to the points
        const wave = Math.sin(pulseTime + (point.baseY * 0.08)) * (isActive ? 14 : 4);
        const scaleFactor = 1 + wave / 100;

        const px = x1 * scaleFactor;
        const py = y2 * scaleFactor;
        const pz = z2;

        // 3D perspective projection
        const cameraDistance = 240;
        const projScale = cameraDistance / (cameraDistance + pz);
        const screenX = width / 2 + px * projScale;
        const screenY = height / 2 + py * projScale;

        // Set point styling based on depth (z-index)
        const alpha = Math.max(0.1, (pz + 120) / 240);
        ctx.fillStyle = isActive 
          ? `rgba(6, 182, 212, ${alpha * 0.95})` // Cyan active
          : `rgba(99, 102, 241, ${alpha * 0.85})`; // Indigo idle
        
        ctx.shadowBlur = isActive ? 12 : 5;
        ctx.shadowColor = isActive ? "rgba(6, 182, 212, 0.6)" : "rgba(99, 102, 241, 0.4)";

        // Draw point circle
        ctx.beginPath();
        ctx.arc(screenX, screenY, Math.max(1, 2.5 * projScale), 0, Math.PI * 2);
        ctx.fill();
      });

      // Clear shadows for performance
      ctx.shadowBlur = 0;

      animationId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationId);
    };
  }, [isActive]);

  return (
    <div className="flex flex-col items-center justify-center space-y-4">
      {/* 3D Holo Orb Viewport */}
      <div className="relative group">
        {/* Glow backdrop ring */}
        <div className={`absolute -inset-0.5 rounded-full bg-gradient-to-r ${isActive ? 'from-cyan-500 to-indigo-500 blur-2xl opacity-40' : 'from-indigo-600 to-purple-600 blur-xl opacity-20'} transition-all duration-700 pointer-events-none`} />
        
        <div className="relative rounded-full border border-gray-800 bg-gray-950/65 overflow-hidden flex items-center justify-center p-4">
          <canvas ref={canvasRef} className="w-80 h-80 cursor-pointer" onClick={() => setIsActive(!isActive)} />
          
          {/* Audio interface frequency scanner indicators */}
          <div className="absolute bottom-4 flex gap-1 items-center justify-center">
            <Activity className={`w-3.5 h-3.5 ${isActive ? 'text-cyan-400 animate-pulse' : 'text-indigo-400/60'}`} />
            <span className="text-[9px] uppercase tracking-widest font-mono text-gray-500 font-bold">
              {isActive ? 'Jarvis Hologram: Listening' : 'Jarvis Hologram: Idle'}
            </span>
          </div>
        </div>
      </div>

      {/* Mode Controls */}
      <div className="flex items-center gap-2">
        <button onClick={() => setIsActive(!isActive)} className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 ${isActive ? 'bg-cyan-500 text-black shadow-lg shadow-cyan-500/20' : 'bg-indigo-600 hover:bg-indigo-500 text-white'}`}>
          {isActive ? <Volume2 className="w-3.5 h-3.5 animate-bounce" /> : <Play className="w-3.5 h-3.5" />}
          {isActive ? "Pulse active" : "Test Hologram Pulse"}
        </button>
      </div>
    </div>
  );
};
