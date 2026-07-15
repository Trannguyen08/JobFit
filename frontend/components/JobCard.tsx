"use client";
import React from "react";
import { MapPin, DollarSign, Calendar, Users, ExternalLink, ChevronRight } from "lucide-react";
import type { JobPosting } from "@/lib/types";
import ScoreRing from "./ScoreRing";

const LEVEL_LABELS: Record<string, string> = {
  intern: "Intern", fresher: "Fresher", junior: "Junior",
  middle: "Middle", senior: "Senior", tech_lead: "Tech Lead",
};

const SOURCE_COLORS: Record<string, string> = {
  topcv: "#06b6d4", itviec: "#f97316", careerviet: "#8b5cf6",
  vietnamworks: "#ec4899", linkedin: "#0077b5", default: "#94a3b8",
};

interface Props {
  posting: JobPosting;
  rank: number;
  onClick: () => void;
  animDelay?: number;
}

export default function JobCard({ posting, rank, onClick, animDelay = 0 }: Props) {
  const jd = posting.parsed_json;
  const match = posting.match;
  const score = match?.match_score ?? 0;
  const sourceColor = SOURCE_COLORS[posting.source_adapter] || SOURCE_COLORS.default;

  return (
    <div
      className="glass-card rounded-2xl p-5 cursor-pointer animate-fade-in-up"
      style={{ animationDelay: `${animDelay}ms` }}
      onClick={onClick}
    >
      <div className="flex gap-4">
        {/* Score ring */}
        <div className="shrink-0 flex flex-col items-center gap-1">
          <ScoreRing score={score} size={68} />
          <span className="text-xs font-medium" style={{ color: "var(--text-muted)" }}>
            #{rank}
          </span>
        </div>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex items-start justify-between gap-2 mb-1">
            <div>
              <h3 className="font-semibold text-base leading-tight" style={{ color: "var(--text)" }}>
                {jd?.job_title || "Vị trí chưa xác định"}
              </h3>
              <p className="text-sm mt-0.5 font-medium" style={{ color: "#818cf8" }}>
                {jd?.company_name || "N/A"}
              </p>
            </div>
            <ChevronRight size={16} className="shrink-0 mt-1" style={{ color: "var(--text-muted)" }} />
          </div>

          {/* Badges */}
          <div className="flex flex-wrap gap-1.5 mb-3">
            <span className="badge badge-source" style={{ background: `${sourceColor}18`, color: sourceColor, borderColor: `${sourceColor}30` }}>
              {jd?.source_platform || posting.source_name}
            </span>
            {jd?.level && (
              <span className="badge badge-level">{LEVEL_LABELS[jd.level] || jd.level}</span>
            )}
            <span
              className={`badge ${score >= 75 ? "badge-score-high" : score >= 50 ? "badge-score-mid" : "badge-score-low"}`}
            >
              {score >= 75 ? "✓ Phù hợp cao" : score >= 50 ? "~ Phù hợp vừa" : "! Cần cải thiện"}
            </span>
          </div>

          {/* Meta info */}
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs" style={{ color: "var(--text-muted)" }}>
            {jd?.salary_range && (
              <span className="flex items-center gap-1">
                <DollarSign size={11} />
                {jd.salary_range}
              </span>
            )}
            {jd?.location && (
              <span className="flex items-center gap-1">
                <MapPin size={11} />
                {jd.location}
              </span>
            )}
            {jd?.posted_at && (
              <span className="flex items-center gap-1">
                <Calendar size={11} />
                {new Date(jd.posted_at).toLocaleDateString("vi-VN")}
              </span>
            )}
          </div>

          {/* Tech stack preview */}
          {jd?.tech_stack && jd.tech_stack.length > 0 && (
            <div className="flex flex-wrap gap-1 mt-3">
              {jd.tech_stack.slice(0, 5).map((tech) => (
                <span
                  key={tech}
                  className="text-xs px-2 py-0.5 rounded-md"
                  style={{
                    background: "rgba(99,102,241,0.1)",
                    color: "#a5b4fc",
                    border: "1px solid rgba(99,102,241,0.2)",
                  }}
                >
                  {tech}
                </span>
              ))}
              {jd.tech_stack.length > 5 && (
                <span className="text-xs px-2 py-0.5" style={{ color: "var(--text-muted)" }}>
                  +{jd.tech_stack.length - 5}
                </span>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
