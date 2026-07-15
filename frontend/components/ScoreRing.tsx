"use client";
import React, { useEffect, useRef, useState } from "react";

interface Props {
  score: number; // 0-100
  size?: number;
  strokeWidth?: number;
  animated?: boolean;
}

function getScoreColor(score: number): string {
  if (score >= 75) return "#10b981";  // green
  if (score >= 50) return "#f59e0b";  // amber
  return "#ef4444";                    // red
}

export default function ScoreRing({ score, size = 72, strokeWidth = 6, animated = true }: Props) {
  const [displayScore, setDisplayScore] = useState(0);
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const progress = (displayScore / 100) * circumference;
  const offset = circumference - progress;
  const color = getScoreColor(score);

  useEffect(() => {
    if (!animated) { setDisplayScore(score); return; }
    let start: number | null = null;
    const duration = 1000;
    const animate = (ts: number) => {
      if (!start) start = ts;
      const elapsed = ts - start;
      const fraction = Math.min(elapsed / duration, 1);
      // Ease out cubic
      const eased = 1 - Math.pow(1 - fraction, 3);
      setDisplayScore(Math.round(eased * score));
      if (fraction < 1) requestAnimationFrame(animate);
    };
    requestAnimationFrame(animate);
  }, [score, animated]);

  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          className="score-ring-track"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
        />
        <circle
          className="score-ring-fill"
          cx={size / 2}
          cy={size / 2}
          r={radius}
          strokeWidth={strokeWidth}
          stroke={color}
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="absolute flex flex-col items-center">
        <span className="font-bold leading-none" style={{ fontSize: size * 0.22, color }}>
          {displayScore}
        </span>
        <span className="text-xs leading-none" style={{ color: "var(--text-muted)", fontSize: size * 0.12 }}>
          %
        </span>
      </div>
    </div>
  );
}
