"use client";
import React, { useState } from "react";
import {
  X, ExternalLink, CheckCircle2, XCircle, Lightbulb,
  ChevronDown, ChevronUp, Target, BookOpen, Zap
} from "lucide-react";
import type { JobPosting } from "@/lib/types";
import ScoreRing from "./ScoreRing";

interface Props {
  posting: JobPosting;
  onClose: () => void;
}

export default function FeedbackModal({ posting, onClose }: Props) {
  const [activeTab, setActiveTab] = useState<"overview" | "feedback" | "requirements">("overview");
  const jd = posting.parsed_json;
  const match = posting.match;

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) onClose();
  };

  const score = match?.match_score ?? 0;

  // Parse feedback from string
  const matchingSkills: string[] = (match as any)?.matching_skills || [];
  const missingSkills: string[] = (match as any)?.missing_skills || [];
  const strengths: string[] = (match as any)?.strengths || [];
  const applicationAdvice: string = (match as any)?.application_advice || "";

  return (
    <div className="modal-backdrop" onClick={handleBackdropClick}>
      <div
        className="relative w-full max-w-3xl max-h-[90vh] overflow-hidden rounded-2xl flex flex-col"
        style={{
          background: "rgba(15, 15, 35, 0.98)",
          border: "1px solid rgba(255,255,255,0.1)",
          boxShadow: "0 40px 80px rgba(0,0,0,0.8)",
        }}
      >
        {/* Header */}
        <div
          className="flex items-start gap-4 p-6 border-b"
          style={{ borderColor: "rgba(255,255,255,0.08)" }}
        >
          <ScoreRing score={score} size={64} />
          <div className="flex-1 min-w-0">
            <h2 className="text-lg font-bold" style={{ color: "var(--text)" }}>
              {jd?.job_title}
            </h2>
            <p className="text-sm mt-0.5" style={{ color: "#818cf8" }}>
              {jd?.company_name} · {jd?.source_platform}
            </p>
            {posting.source_url && (
              <a
                href={posting.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs mt-1 hover:underline"
                style={{ color: "var(--text-muted)" }}
              >
                Xem tin gốc <ExternalLink size={11} />
              </a>
            )}
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-lg hover:bg-white/10 transition-colors shrink-0"
            style={{ color: "var(--text-muted)" }}
          >
            <X size={18} />
          </button>
        </div>

        {/* Tabs */}
        <div className="flex border-b px-6" style={{ borderColor: "rgba(255,255,255,0.08)" }}>
          {(["overview", "feedback", "requirements"] as const).map((tab) => {
            const labels = { overview: "Tổng quan", feedback: "Feedback CV", requirements: "Yêu cầu" };
            return (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className="px-4 py-3 text-sm font-medium transition-all relative"
                style={{
                  color: activeTab === tab ? "var(--primary-light)" : "var(--text-muted)",
                  borderBottom: activeTab === tab ? "2px solid var(--primary)" : "2px solid transparent",
                }}
              >
                {labels[tab]}
              </button>
            );
          })}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {activeTab === "overview" && (
            <div className="space-y-5">
              {/* Score breakdown */}
              <div>
                <h3 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: "var(--text)" }}>
                  <Target size={14} style={{ color: "var(--primary-light)" }} />
                  Điểm số phân tích
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  {Object.entries((match as any)?.score_breakdown || {}).map(([key, val]) => {
                    const labels: Record<string, string> = {
                      skills_match: "Kỹ năng kỹ thuật",
                      experience_match: "Kinh nghiệm",
                      education_match: "Học vấn",
                      level_match: "Cấp độ",
                    };
                    const v = val as number;
                    return (
                      <div key={key} className="glass-card rounded-xl p-3" style={{ cursor: "default" }}>
                        <p className="text-xs mb-1.5" style={{ color: "var(--text-muted)" }}>{labels[key] || key}</p>
                        <div className="flex items-center gap-2">
                          <div className="flex-1 h-1.5 rounded-full" style={{ background: "rgba(255,255,255,0.07)" }}>
                            <div
                              className="h-full rounded-full transition-all"
                              style={{
                                width: `${v}%`,
                                background: v >= 75 ? "#10b981" : v >= 50 ? "#f59e0b" : "#ef4444",
                              }}
                            />
                          </div>
                          <span className="text-xs font-semibold" style={{ color: "var(--text)", minWidth: 28 }}>
                            {v}%
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Matching / Missing skills */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <h4 className="text-xs font-semibold mb-2 flex items-center gap-1.5" style={{ color: "#34d399" }}>
                    <CheckCircle2 size={12} /> Kỹ năng phù hợp ({matchingSkills.length})
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {matchingSkills.length > 0
                      ? matchingSkills.map((s) => (
                          <span key={s} className="text-xs px-2 py-0.5 rounded-md"
                            style={{ background: "rgba(16,185,129,0.1)", color: "#34d399", border: "1px solid rgba(16,185,129,0.2)" }}>
                            {s}
                          </span>
                        ))
                      : <p className="text-xs" style={{ color: "var(--text-muted)" }}>Không tìm thấy</p>
                    }
                  </div>
                </div>
                <div>
                  <h4 className="text-xs font-semibold mb-2 flex items-center gap-1.5" style={{ color: "#f87171" }}>
                    <XCircle size={12} /> Kỹ năng thiếu ({missingSkills.length})
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {missingSkills.length > 0
                      ? missingSkills.map((s) => (
                          <span key={s} className="text-xs px-2 py-0.5 rounded-md"
                            style={{ background: "rgba(239,68,68,0.1)", color: "#f87171", border: "1px solid rgba(239,68,68,0.2)" }}>
                            {s}
                          </span>
                        ))
                      : <p className="text-xs" style={{ color: "var(--text-muted)" }}>Không có kỹ năng thiếu!</p>
                    }
                  </div>
                </div>
              </div>

              {/* Strengths */}
              {strengths.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold mb-2 flex items-center gap-1.5" style={{ color: "#fbbf24" }}>
                    <Zap size={12} /> Điểm mạnh
                  </h4>
                  <ul className="space-y-1.5">
                    {strengths.map((s, i) => (
                      <li key={i} className="flex items-start gap-2 text-xs" style={{ color: "var(--text-muted)" }}>
                        <span className="mt-0.5 text-amber-400">•</span> {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {activeTab === "feedback" && (
            <div className="space-y-4">
              <div
                className="rounded-xl p-4"
                style={{ background: "rgba(99,102,241,0.07)", border: "1px solid rgba(99,102,241,0.2)" }}
              >
                <h3 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: "#a5b4fc" }}>
                  <Lightbulb size={14} /> Gợi ý cải thiện CV cho vị trí này
                </h3>
                <p className="text-sm leading-relaxed whitespace-pre-wrap" style={{ color: "var(--text-muted)" }}>
                  {match?.cv_feedback || "Chưa có feedback chi tiết."}
                </p>
              </div>

              {applicationAdvice && (
                <div
                  className="rounded-xl p-4"
                  style={{ background: "rgba(16,185,129,0.07)", border: "1px solid rgba(16,185,129,0.2)" }}
                >
                  <h3 className="text-sm font-semibold mb-2" style={{ color: "#34d399" }}>
                    💡 Lời khuyên khi apply
                  </h3>
                  <p className="text-sm leading-relaxed" style={{ color: "var(--text-muted)" }}>
                    {applicationAdvice}
                  </p>
                </div>
              )}
            </div>
          )}

          {activeTab === "requirements" && (
            <div className="space-y-4">
              {/* Job requirements */}
              {jd?.job_requirements?.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold mb-2 flex items-center gap-2" style={{ color: "var(--text)" }}>
                    <BookOpen size={14} style={{ color: "var(--primary-light)" }} />
                    Yêu cầu kỹ thuật
                  </h3>
                  <ul className="space-y-1.5">
                    {jd.job_requirements.map((req, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm" style={{ color: "var(--text-muted)" }}>
                        <span className="mt-1 w-1.5 h-1.5 rounded-full shrink-0" style={{ background: "var(--primary-light)" }} />
                        {req}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Candidate requirements */}
              {jd?.candidate_requirements?.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold mb-2 flex items-center gap-2" style={{ color: "var(--text)" }}>
                    <CheckCircle2 size={14} style={{ color: "#34d399" }} />
                    Yêu cầu ứng viên
                  </h3>
                  <ul className="space-y-1.5">
                    {jd.candidate_requirements.map((req, i) => (
                      <li key={i} className="flex items-start gap-2 text-sm" style={{ color: "var(--text-muted)" }}>
                        <span className="mt-1 w-1.5 h-1.5 rounded-full shrink-0" style={{ background: "#34d399" }} />
                        {req}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Benefits */}
              {jd?.benefits?.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold mb-2" style={{ color: "#fbbf24" }}>
                    🎁 Phúc lợi
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {jd.benefits.map((b, i) => (
                      <span key={i} className="text-xs px-2.5 py-1 rounded-lg"
                        style={{ background: "rgba(245,158,11,0.1)", color: "#fbbf24", border: "1px solid rgba(245,158,11,0.2)" }}>
                        {b}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
