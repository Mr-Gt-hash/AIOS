import React, { useEffect, useRef } from "react";

export const ThreeDBackground: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animationId: number;
    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    let mouseX = 0;
    let mouseY = 0;
    let targetMouseX = 0;
    let targetMouseY = 0;

    const handleResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    };

    const handleMouseMove = (e: MouseEvent) => {
      targetMouseX = (e.clientX - width / 2) * 0.15;
      targetMouseY = (e.clientY - height / 2) * 0.15;
    };

    window.addEventListener("resize", handleResize);
    window.addEventListener("mousemove", handleMouseMove);

    // 3D Point projection helper
    interface Point3D {
      x: number;
      y: number;
      z: number;
    }

    const project = (point: Point3D, yaw: number, pitch: number, roll: number) => {
      // Rotation matrices
      let x = point.x;
      let y = point.y;
      let z = point.z;

      // Rotate Yaw (Z axis)
      let cosY = Math.cos(yaw), sinY = Math.sin(yaw);
      let x1 = x * cosY - y * sinY;
      let y1 = x * sinY + y * cosY;

      // Rotate Pitch (X axis)
      let cosP = Math.cos(pitch), sinP = Math.sin(pitch);
      let y2 = y1 * cosP - z * sinP;
      let z2 = y1 * sinP + z * cosP;

      // Rotate Roll (Y axis)
      let cosR = Math.cos(roll), sinR = Math.sin(roll);
      let x3 = x1 * cosR + z2 * sinR;
      let z3 = -x1 * sinR + z2 * cosR;

      // Perspective projection
      const cameraDistance = 300;
      const scale = cameraDistance / (cameraDistance + z3);
      return {
        x: x3 * scale,
        y: y2 * scale,
        scale: scale,
        z: z3
      };
    };

    // 3D Shapes definitions
    const makeCube = (size: number): Point3D[] => [
      { x: -size, y: -size, z: -size },
      { x: size, y: -size, z: -size },
      { x: size, y: size, z: -size },
      { x: -size, y: size, z: -size },
      { x: -size, y: -size, z: size },
      { x: size, y: -size, z: size },
      { x: size, y: size, z: size },
      { x: -size, y: size, z: size }
    ];

    const cubeEdges = [
      [0, 1], [1, 2], [2, 3], [3, 0], // Back face
      [4, 5], [5, 6], [6, 7], [7, 4], // Front face
      [0, 4], [1, 5], [2, 6], [3, 7]  // Connectors
    ];

    // Floating objects configuration
    const shapes = [
      {
        vertices: makeCube(30),
        edges: cubeEdges,
        pos: { x: -width * 0.25, y: -height * 0.2, z: 0 },
        rot: { x: 0, y: 0, z: 0 },
        speed: { x: 0.005, y: 0.008, z: 0.003 },
        color: "rgba(99, 102, 241, 0.45)" // Indigo glow
      },
      {
        vertices: makeCube(25),
        edges: cubeEdges,
        pos: { x: width * 0.3, y: height * 0.15, z: 50 },
        rot: { x: 0.5, y: 0.2, z: 0.1 },
        speed: { x: -0.004, y: 0.006, z: -0.007 },
        color: "rgba(168, 85, 247, 0.45)" // Purple glow
      },
      {
        vertices: makeCube(35),
        edges: cubeEdges,
        pos: { x: -width * 0.2, y: height * 0.25, z: -20 },
        rot: { x: 0.2, y: 0.5, z: 0.3 },
        speed: { x: 0.007, y: -0.003, z: 0.005 },
        color: "rgba(236, 72, 153, 0.4)" // Pink glow
      }
    ];

    let gridOffset = 0;

    const render = () => {
      ctx.fillStyle = "#040710";
      ctx.fillRect(0, 0, width, height);

      // Smooth mouse interpolations
      mouseX += (targetMouseX - mouseX) * 0.05;
      mouseY += (targetMouseY - mouseY) * 0.05;

      // 1. Draw glowing 3D perspective grid floor
      ctx.lineWidth = 1;
      ctx.shadowBlur = 0;
      const gridY = height * 0.65;
      const gridWidth = width * 1.5;
      const lines = 28;

      ctx.strokeStyle = "rgba(99, 102, 241, 0.06)";
      
      // Horizontal perspective grid lines
      gridOffset = (gridOffset + 0.6) % 30;
      for (let i = 0; i < 20; i++) {
        const y = gridY + Math.pow(i, 2) * 1.5 + gridOffset;
        if (y < height) {
          ctx.beginPath();
          ctx.moveTo(width / 2 - gridWidth * (y - gridY) / (height - gridY), y);
          ctx.lineTo(width / 2 + gridWidth * (y - gridY) / (height - gridY), y);
          ctx.stroke();
        }
      }

      // Vanishing point perspective grid lines
      for (let i = -lines / 2; i <= lines / 2; i++) {
        const xRatio = i / (lines / 2);
        ctx.beginPath();
        ctx.moveTo(width / 2 + mouseX, gridY + mouseY);
        ctx.lineTo(width / 2 + xRatio * gridWidth * 1.8 + mouseX, height);
        ctx.stroke();
      }

      // 2. Render floating 3D Wireframe objects
      shapes.forEach((shape) => {
        // Rotate shape
        shape.rot.x += shape.speed.x;
        shape.rot.y += shape.speed.y;
        shape.rot.z += shape.speed.z;

        // Project vertices
        const projected = shape.vertices.map((v) => {
          const proj = project(v, shape.rot.x, shape.rot.y, shape.rot.z);
          // Apply position shift and mouse parallax offset
          return {
            x: width / 2 + shape.pos.x + proj.x + mouseX * (1 + proj.z * 0.002),
            y: height / 2 + shape.pos.y + proj.y + mouseY * (1 + proj.z * 0.002)
          };
        });

        // Draw edges
        ctx.lineWidth = 1.5;
        ctx.shadowBlur = 12;
        ctx.shadowColor = shape.color;
        ctx.strokeStyle = shape.color;

        shape.edges.forEach((edge) => {
          const p1 = projected[edge[0]];
          const p2 = projected[edge[1]];
          ctx.beginPath();
          ctx.moveTo(p1.x, p1.y);
          ctx.lineTo(p2.x, p2.y);
          ctx.stroke();
        });
      });

      // Clear shadows for normal layouts
      ctx.shadowBlur = 0;

      animationId = requestAnimationFrame(render);
    };

    render();

    return () => {
      window.removeEventListener("resize", handleResize);
      window.removeEventListener("mousemove", handleMouseMove);
      cancelAnimationFrame(animationId);
    };
  }, []);

  return <canvas ref={canvasRef} className="fixed top-0 left-0 w-full h-full -z-20 pointer-events-none" />;
};
