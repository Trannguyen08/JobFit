"use client";
import React, { useState, useMemo } from "react";
import {
  X,
  ExternalLink,
  CheckCircle2,
  XCircle,
  Lightbulb,
  Target,
  BookOpen,
  Zap,
  User,
  Briefcase,
  GraduationCap,
  Code2,
  Mail,
  Phone,
  Globe,
  ChevronRight,
  AlertCircle,
  Star,
} from "lucide-react";
import type { JobPosting, CvProfile } from "@/lib/types";
import ScoreRing from "./ScoreRing";

interface Props {
  posting: JobPosting;
  cvProfile?: CvProfile;
  onClose: () => void;
}

// ── CV Section parsers ──────────────────────────────────────────────────────

interface CvSection {
  id: string;
  title: string;
  icon: React.ComponentType<{ size?: number; style?: React.CSSProperties }>;
  content: React.ReactNode;
  hasIssue?: boolean;
}

function parseFeedbackSections(feedback: string): Record<string, string[]> {
  if (!feedback) return {};
  const sections: Record<string, string[]> = { general: [] };
  let current = "general";

  const lines = feedback.split(/\n/);
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed) continue;

    // Detect section headings (e.g. "## Contact:", "**Skills:**", "Contact Info:")
    const heading = trimmed.match(/^[#*\-]*\s*([A-ZÀ-Ỹa-zà-ỹ\s\/]+)[:\-*#]+\s*$/);
    if (heading) {
      current = heading[1].trim().toLowerCase();
      if (!sections[current]) sections[current] = [];
      continue;
    }

    // Bullet points
    const bullet = trimmed.replace(/^[-*•·▪▸▹►▶→]\s*/, "");
    if (bullet) {
      if (!sections[current]) sections[current] = [];
      sections[current].push(bullet);
    }
  }

  return sections;
}

// Keyword-based section hint matching
function getFeedbackHints(feedback: string, sectionKey: string): string[] {
  if (!feedback) return [];
  const keywordMap: Record<string, string[]> = {
    contact: ["email", "phone", "linkedin", "github", "liên hệ", "contact"],
    skills: ["skill", "kỹ năng", "technology", "framework", "tool", "stack"],
    experience: ["kinh nghiệm", "experience", "work", "project", "dự án"],
    education: ["học vấn", "education", "degree", "university", "trường"],
    summary: ["tóm tắt", "summary", "objective", "profile", "giới thiệu"],
  };

  const keywords = keywordMap[sectionKey] || [sectionKey];
  const lines = feedback.split(/\n/).map((l) => l.trim()).filter(Boolean);
  const hints: string[] = [];
  let capture = false;

  for (const line of lines) {
    const lower = line.toLowerCase();
    if (keywords.some((k) => lower.includes(k))) {
      capture = true;
    }
    if (capture && line.match(/^[-*•·]/)) {
      hints.push(line.replace(/^[-*•·]\s*/, ""));
    }
    if (capture && line.match(/^#+/) && !keywords.some((k) => lower.includes(k))) {
      capture = false;
    }
  }

  return hints.slice(0, 5);
}

// ── Annotation badge ─────────────────────────────────────────────────────────
function Badge({ n, hasIssue }: { n: number; hasIssue?: boolean }) {
  return (
    <span
      className="inline-flex items-center justify-center rounded-full text-[9px] font-bold shrink-0"
      style={{
        width: 16,
        height: 16,
        background: hasIssue ? "rgba(239,68,68,0.2)" : "rgba(99,102,241,0.2)",
        color: hasIssue ? "#f87171" : "#a5b4fc",
        border: `1px solid ${hasIssue ? "rgba(239,68,68,0.3)" : "rgba(99,102,241,0.3)"}`,
      }}
    >
      {n}
    </span>
  );
}

// ── Suggestion item ───────────────────────────────────────────────────────────
function SuggestionItem({ n, text, hasIssue }: { n: number; text: string; hasIssue?: boolean }) {
  return (
    <div className="flex gap-2 items-start py-2 px-3 rounded-lg" style={{ background: "rgba(255,255,255,0.02)" }}>
      <Badge n={n} hasIssue={hasIssue} />
      <p className="text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>{text}</p>
    </div>
  );
}

export default function FeedbackModal({ posting, cvProfile, onClose }: Props) {
  const [activeTab, setActiveTab] = useState<"feedback" | "overview" | "requirements">("feedback");
  const jd = posting.parsed_json;
  const match = posting.match;
  const cv = cvProfile?.parsed_json || (posting as any).cv_profile?.parsed_json;

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget) onClose();
  };

  const score = match?.match_score ?? 0;
  const matchingSkills: string[] = match?.matching_skills || (match as any)?.matching_skills || [];
  const missingSkills: string[] = match?.missing_skills || (match as any)?.missing_skills || [];
  const strengths: string[] = match?.strengths || (match as any)?.strengths || [];
  const applicationAdvice: string = match?.application_advice || (match as any)?.application_advice || "";
  const feedbackText: string = match?.cv_feedback || "";

  // Parse feedback into annotated hints
  const contactHints = useMemo(() => getFeedbackHints(feedbackText, "contact"), [feedbackText]);
  const skillsHints = useMemo(() => getFeedbackHints(feedbackText, "skills"), [feedbackText]);
  const expHints = useMemo(() => getFeedbackHints(feedbackText, "experience"), [feedbackText]);
  const eduHints = useMemo(() => getFeedbackHints(feedbackText, "education"), [feedbackText]);
  const summaryHints = useMemo(() => getFeedbackHints(feedbackText, "summary"), [feedbackText]);

  // Build annotation array — sections that have feedback hints
  const annotations: { sectionId: string; hints: string[]; label: string }[] = [
    { sectionId: "contact", hints: contactHints, label: "Thông tin liên hệ" },
    { sectionId: "summary", hints: summaryHints, label: "Tóm tắt" },
    { sectionId: "skills", hints: skillsHints, label: "Kỹ năng" },
    { sectionId: "experience", hints: expHints, label: "Kinh nghiệm" },
    { sectionId: "education", hints: eduHints, label: "Học vấn" },
  ].filter((a) => a.hints.length > 0);

  // Fallback: if no structured hints found, show raw feedback lines
  const generalHints = useMemo(() => {
    if (annotations.length > 0) return [];
    return feedbackText
      .split(/\n/)
      .map((l) => l.trim().replace(/^[-*•·▪▸]\s*/, ""))
      .filter((l) => l.length > 10)
      .slice(0, 12);
  }, [feedbackText, annotations.length]);

  // Annotation counter
  let annotationCounter = 0;
  const getAnnotationIdx = (sectionId: string) => {
    const idx = annotations.findIndex((a) => a.sectionId === sectionId);
    return idx >= 0 ? idx + 1 : null;
  };

  return (
    <div className="modal-backdrop" onClick={handleBackdropClick}>
      <div
        className="relative w-full max-h-[92vh] overflow-hidden rounded-2xl flex flex-col"
        style={{
          background: "rgba(10, 10, 30, 0.99)",
          border: "1px solid rgba(255,255,255,0.08)",
          boxShadow: "0 40px 100px rgba(0,0,0,0.9)",
          maxWidth: "92vw",
          width: "min(1200px, 92vw)",
        }}
      >
        {/* ── Header ── */}
        <div
          className="flex items-start gap-4 p-5 border-b shrink-0"
          style={{ borderColor: "rgba(255,255,255,0.06)" }}
        >
          <ScoreRing score={score} size={56} />
          <div className="flex-1 min-w-0">
            <h2 className="text-base font-bold leading-snug" style={{ color: "var(--text)" }}>
              {jd?.job_title}
            </h2>
            <p className="text-sm mt-0.5" style={{ color: "#818cf8" }}>
              {jd?.company_name}
              {jd?.source_platform && ` · ${jd.source_platform}`}
            </p>
            {posting.source_url && (
              <a
                href={posting.source_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-xs mt-1 hover:underline"
                style={{ color: "var(--text-muted)" }}
              >
                Xem tin gốc <ExternalLink size={10} />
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

        {/* ── Tabs ── */}
        <div className="flex border-b px-5 shrink-0" style={{ borderColor: "rgba(255,255,255,0.06)" }}>
          {(["feedback", "overview", "requirements"] as const).map((tab) => {
            const labels = {
              feedback: "📝 Feedback CV",
              overview: "📊 Tổng quan",
              requirements: "📋 Yêu cầu JD",
            };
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

        {/* ── FEEDBACK TAB — 2-Panel Layout ── */}
        {activeTab === "feedback" && (
          <div className="flex flex-1 overflow-hidden min-h-0">
            {/* LEFT: CV Viewer */}
            <div
              className="w-[40%] border-r overflow-y-auto flex-shrink-0 p-5 space-y-4"
              style={{ borderColor: "rgba(255,255,255,0.06)" }}
            >
              <div className="flex items-center gap-2 mb-1">
                <p className="text-[10px] font-bold uppercase tracking-widest" style={{ color: "rgba(255,255,255,0.3)" }}>
                  CV Của Bạn
                </p>
                <span
                  className="text-[9px] px-1.5 py-0.5 rounded"
                  style={{ background: "rgba(239,68,68,0.1)", color: "#f87171", border: "1px solid rgba(239,68,68,0.2)" }}
                >
                  {annotations.length > 0 ? `${annotations.length} điểm cần sửa` : generalHints.length > 0 ? "có gợi ý" : "OK"}
                </span>
              </div>

              {/* Contact Section */}
              <CvSection
                title="Thông tin liên hệ"
                icon={User}
                annotationIdx={getAnnotationIdx("contact")}
                hasIssue={contactHints.length > 0}
              >
                {cv ? (
                  <div className="space-y-1">
                    {cv.full_name && (
                      <p className="text-sm font-semibold" style={{ color: "var(--text)" }}>
                        {cv.full_name}
                      </p>
                    )}
                    {cv.email && (
                      <p className="text-xs flex items-center gap-1.5" style={{ color: "var(--text-muted)" }}>
                        <Mail size={10} /> {cv.email as string}
                      </p>
                    )}
                    {(cv as any).phone && (
                      <p className="text-xs flex items-center gap-1.5" style={{ color: "var(--text-muted)" }}>
                        <Phone size={10} /> {(cv as any).phone}
                      </p>
                    )}
                    {(cv as any).linkedin && (
                      <p className="text-xs flex items-center gap-1.5" style={{ color: "#818cf8" }}>
                        <Globe size={10} /> LinkedIn
                      </p>
                    )}
                  </div>
                ) : (
                  <p className="text-xs italic" style={{ color: "var(--text-muted)" }}>
                    Chưa tải được thông tin CV
                  </p>
                )}
              </CvSection>

              {/* Summary */}
              {(cv as any)?.summary && (
                <CvSection
                  title="Tóm tắt"
                  icon={Star}
                  annotationIdx={getAnnotationIdx("summary")}
                  hasIssue={summaryHints.length > 0}
                >
                  <p className="text-xs leading-relaxed line-clamp-3" style={{ color: "var(--text-muted)" }}>
                    {(cv as any).summary}
                  </p>
                </CvSection>
              )}

              {/* Skills */}
              <CvSection
                title="Kỹ năng"
                icon={Code2}
                annotationIdx={getAnnotationIdx("skills")}
                hasIssue={skillsHints.length > 0}
              >
                {cv?.skills && cv.skills.length > 0 ? (
                  <div className="flex flex-wrap gap-1">
                    {cv.skills.slice(0, 16).map((skill) => (
                      <span
                        key={skill}
                        className="text-[10px] px-1.5 py-0.5 rounded"
                        style={{
                          background: matchingSkills.includes(skill)
                            ? "rgba(52,211,153,0.1)"
                            : missingSkills.includes(skill)
                            ? "rgba(239,68,68,0.08)"
                            : "rgba(255,255,255,0.04)",
                          color: matchingSkills.includes(skill)
                            ? "#34d399"
                            : missingSkills.includes(skill)
                            ? "#f87171"
                            : "var(--text-muted)",
                          border: `1px solid ${
                            matchingSkills.includes(skill)
                              ? "rgba(52,211,153,0.2)"
                              : missingSkills.includes(skill)
                              ? "rgba(239,68,68,0.15)"
                              : "rgba(255,255,255,0.06)"
                          }`,
                        }}
                      >
                        {skill}
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs italic" style={{ color: "var(--text-muted)" }}>Không có dữ liệu</p>
                )}
              </CvSection>

              {/* Work Experience */}
              <CvSection
                title="Kinh nghiệm"
                icon={Briefcase}
                annotationIdx={getAnnotationIdx("experience")}
                hasIssue={expHints.length > 0}
              >
                {cv?.work_experience && cv.work_experience.length > 0 ? (
                  <div className="space-y-2.5">
                    {cv.work_experience.slice(0, 3).map((exp, i) => (
                      <div key={i}>
                        <p className="text-xs font-semibold" style={{ color: "var(--text)" }}>
                          {exp.position}
                        </p>
                        <p className="text-[10px]" style={{ color: "#818cf8" }}>
                          {exp.company}
                          {exp.duration && ` · ${exp.duration}`}
                        </p>
                        {exp.description && (
                          <p className="text-[10px] mt-0.5 line-clamp-2" style={{ color: "var(--text-muted)" }}>
                            {exp.description}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs italic" style={{ color: "var(--text-muted)" }}>Không có dữ liệu</p>
                )}
              </CvSection>

              {/* Education */}
              <CvSection
                title="Học vấn"
                icon={GraduationCap}
                annotationIdx={getAnnotationIdx("education")}
                hasIssue={eduHints.length > 0}
              >
                {cv?.education && cv.education.length > 0 ? (
                  <div className="space-y-2">
                    {cv.education.slice(0, 2).map((edu, i) => (
                      <div key={i}>
                        <p className="text-xs font-semibold" style={{ color: "var(--text)" }}>
                          {edu.degree} - {edu.major}
                        </p>
                        <p className="text-[10px]" style={{ color: "var(--text-muted)" }}>
                          {edu.school}
                          {edu.year && ` · ${edu.year}`}
                        </p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs italic" style={{ color: "var(--text-muted)" }}>Không có dữ liệu</p>
                )}
              </CvSection>
            </div>

            {/* RIGHT: CV Improvement Suggestions */}
            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              <div className="flex items-center gap-2 mb-1">
                <Lightbulb size={14} style={{ color: "#a5b4fc" }} />
                <p className="text-[10px] font-bold uppercase tracking-widest" style={{ color: "rgba(255,255,255,0.3)" }}>
                  Gợi ý cải thiện CV cho vị trí này
                </p>
              </div>

              {/* Structured section-by-section suggestions */}
              {annotations.length > 0 ? (
                <div className="space-y-3">
                  {annotations.map((ann, idx) => (
                    <div
                      key={ann.sectionId}
                      className="rounded-xl p-4"
                      style={{
                        background: "rgba(99,102,241,0.04)",
                        border: "1px solid rgba(99,102,241,0.15)",
                      }}
                    >
                      <div className="flex items-center gap-2 mb-3">
                        <Badge n={idx + 1} hasIssue />
                        <h4 className="text-xs font-bold" style={{ color: "#a5b4fc" }}>
                          {ann.label}
                        </h4>
                      </div>
                      <ul className="space-y-2">
                        {ann.hints.map((hint, hi) => (
                          <li key={hi} className="flex items-start gap-2">
                            <ChevronRight size={12} className="shrink-0 mt-0.5" style={{ color: "#818cf8" }} />
                            <span className="text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
                              {hint}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              ) : generalHints.length > 0 ? (
                /* Fallback: raw feedback as list */
                <div
                  className="rounded-xl p-4"
                  style={{ background: "rgba(99,102,241,0.04)", border: "1px solid rgba(99,102,241,0.15)" }}
                >
                  <ul className="space-y-2">
                    {generalHints.map((hint, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <ChevronRight size={12} className="shrink-0 mt-0.5" style={{ color: "#818cf8" }} />
                        <span className="text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
                          {hint}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : feedbackText ? (
                /* Raw text fallback */
                <div
                  className="rounded-xl p-4"
                  style={{ background: "rgba(99,102,241,0.04)", border: "1px solid rgba(99,102,241,0.15)" }}
                >
                  <p className="text-xs leading-relaxed whitespace-pre-wrap" style={{ color: "var(--text-muted)" }}>
                    {feedbackText}
                  </p>
                </div>
              ) : (
                <div
                  className="rounded-xl p-6 text-center"
                  style={{ background: "rgba(255,255,255,0.02)", border: "1px solid rgba(255,255,255,0.05)" }}
                >
                  <AlertCircle size={24} className="mx-auto mb-2 opacity-30" />
                  <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                    Chưa có feedback chi tiết cho CV này.
                  </p>
                </div>
              )}

              {/* Application Advice */}
              {applicationAdvice && (
                <div
                  className="rounded-xl p-4"
                  style={{ background: "rgba(16,185,129,0.05)", border: "1px solid rgba(16,185,129,0.15)" }}
                >
                  <h4 className="text-xs font-bold mb-2 flex items-center gap-2" style={{ color: "#34d399" }}>
                    💡 Lời khuyên khi apply
                  </h4>
                  <p className="text-xs leading-relaxed" style={{ color: "var(--text-muted)" }}>
                    {applicationAdvice}
                  </p>
                </div>
              )}

              {/* Missing skills quick add */}
              {missingSkills.length > 0 && (
                <div
                  className="rounded-xl p-4"
                  style={{ background: "rgba(239,68,68,0.04)", border: "1px solid rgba(239,68,68,0.15)" }}
                >
                  <h4 className="text-xs font-bold mb-2 flex items-center gap-2" style={{ color: "#f87171" }}>
                    <XCircle size={12} /> Kỹ năng cần bổ sung vào CV ({missingSkills.length})
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {missingSkills.map((s) => (
                      <span
                        key={s}
                        className="text-[10px] px-2 py-0.5 rounded-md"
                        style={{
                          background: "rgba(239,68,68,0.1)",
                          color: "#f87171",
                          border: "1px solid rgba(239,68,68,0.2)",
                        }}
                      >
                        + {s}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Strengths */}
              {strengths.length > 0 && (
                <div
                  className="rounded-xl p-4"
                  style={{ background: "rgba(245,158,11,0.05)", border: "1px solid rgba(245,158,11,0.15)" }}
                >
                  <h4 className="text-xs font-bold mb-2 flex items-center gap-2" style={{ color: "#fbbf24" }}>
                    <Zap size={12} /> Điểm mạnh đã có
                  </h4>
                  <ul className="space-y-1">
                    {strengths.map((s, i) => (
                      <li key={i} className="flex items-start gap-2 text-xs" style={{ color: "var(--text-muted)" }}>
                        <span className="mt-0.5 text-amber-400">•</span> {s}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        {/* ── OVERVIEW TAB ── */}
        {activeTab === "overview" && (
          <div className="flex-1 overflow-y-auto p-5 space-y-5">
            {/* Score breakdown */}
            {match?.score_breakdown && Object.keys(match.score_breakdown).length > 0 && (
              <div>
                <h3 className="text-sm font-semibold mb-3 flex items-center gap-2" style={{ color: "var(--text)" }}>
                  <Target size={14} style={{ color: "var(--primary-light)" }} />
                  Điểm số phân tích
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  {Object.entries(match.score_breakdown).map(([key, val]) => {
                    const labels: Record<string, string> = {
                      skills_match: "Kỹ năng kỹ thuật",
                      experience_match: "Kinh nghiệm",
                      education_match: "Học vấn",
                      level_match: "Cấp độ",
                    };
                    const v = (val as number) || 0;
                    return (
                      <div key={key} className="glass-card rounded-xl p-3" style={{ cursor: "default" }}>
                        <p className="text-xs mb-1.5" style={{ color: "var(--text-muted)" }}>
                          {labels[key] || key}
                        </p>
                        <div className="flex items-center gap-2">
                          <div
                            className="flex-1 h-1.5 rounded-full"
                            style={{ background: "rgba(255,255,255,0.07)" }}
                          >
                            <div
                              className="h-full rounded-full transition-all"
                              style={{
                                width: `${v}%`,
                                background:
                                  v >= 75 ? "#10b981" : v >= 50 ? "#f59e0b" : "#ef4444",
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
            )}

            {/* Matching/Missing skills */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <h4 className="text-xs font-semibold mb-2 flex items-center gap-1.5" style={{ color: "#34d399" }}>
                  <CheckCircle2 size={12} /> Kỹ năng phù hợp ({matchingSkills.length})
                </h4>
                <div className="flex flex-wrap gap-1.5">
                  {matchingSkills.length > 0
                    ? matchingSkills.map((s) => (
                        <span
                          key={s}
                          className="text-xs px-2 py-0.5 rounded-md"
                          style={{
                            background: "rgba(16,185,129,0.1)",
                            color: "#34d399",
                            border: "1px solid rgba(16,185,129,0.2)",
                          }}
                        >
                          {s}
                        </span>
                      ))
                    : <p className="text-xs" style={{ color: "var(--text-muted)" }}>Không tìm thấy</p>}
                </div>
              </div>
              <div>
                <h4 className="text-xs font-semibold mb-2 flex items-center gap-1.5" style={{ color: "#f87171" }}>
                  <XCircle size={12} /> Kỹ năng thiếu ({missingSkills.length})
                </h4>
                <div className="flex flex-wrap gap-1.5">
                  {missingSkills.length > 0
                    ? missingSkills.map((s) => (
                        <span
                          key={s}
                          className="text-xs px-2 py-0.5 rounded-md"
                          style={{
                            background: "rgba(239,68,68,0.1)",
                            color: "#f87171",
                            border: "1px solid rgba(239,68,68,0.2)",
                          }}
                        >
                          {s}
                        </span>
                      ))
                    : <p className="text-xs" style={{ color: "var(--text-muted)" }}>Không có kỹ năng thiếu!</p>}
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

        {/* ── REQUIREMENTS TAB ── */}
        {activeTab === "requirements" && (
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {jd?.job_requirements?.length > 0 && (
              <div>
                <h3
                  className="text-sm font-semibold mb-2 flex items-center gap-2"
                  style={{ color: "var(--text)" }}
                >
                  <BookOpen size={14} style={{ color: "var(--primary-light)" }} />
                  Yêu cầu kỹ thuật
                </h3>
                <ul className="space-y-1.5">
                  {jd.job_requirements.map((req, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm" style={{ color: "var(--text-muted)" }}>
                      <span
                        className="mt-1 w-1.5 h-1.5 rounded-full shrink-0"
                        style={{ background: "var(--primary-light)" }}
                      />
                      {req}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {jd?.candidate_requirements?.length > 0 && (
              <div>
                <h3
                  className="text-sm font-semibold mb-2 flex items-center gap-2"
                  style={{ color: "var(--text)" }}
                >
                  <CheckCircle2 size={14} style={{ color: "#34d399" }} />
                  Yêu cầu ứng viên
                </h3>
                <ul className="space-y-1.5">
                  {jd.candidate_requirements.map((req, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm" style={{ color: "var(--text-muted)" }}>
                      <span
                        className="mt-1 w-1.5 h-1.5 rounded-full shrink-0"
                        style={{ background: "#34d399" }}
                      />
                      {req}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {jd?.benefits?.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold mb-2" style={{ color: "#fbbf24" }}>
                  🎁 Phúc lợi
                </h3>
                <div className="flex flex-wrap gap-2">
                  {jd.benefits.map((b, i) => (
                    <span
                      key={i}
                      className="text-xs px-2.5 py-1 rounded-lg"
                      style={{
                        background: "rgba(245,158,11,0.1)",
                        color: "#fbbf24",
                        border: "1px solid rgba(245,158,11,0.2)",
                      }}
                    >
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
  );
}

// ── CV Section wrapper component ────────────────────────────────────────────
function CvSection({
  title,
  icon: Icon,
  children,
  annotationIdx,
  hasIssue,
}: {
  title: string;
  icon: React.ComponentType<{ size?: number; style?: React.CSSProperties }>;
  children: React.ReactNode;
  annotationIdx?: number | null;
  hasIssue?: boolean;
}) {
  return (
    <div
      className="rounded-xl p-3"
      style={{
        background: hasIssue ? "rgba(239,68,68,0.03)" : "rgba(255,255,255,0.02)",
        border: `1px solid ${hasIssue ? "rgba(239,68,68,0.15)" : "rgba(255,255,255,0.05)"}`,
      }}
    >
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center gap-1.5">
          <Icon size={12} style={{ color: hasIssue ? "#f87171" : "var(--primary-light)" }} />
          <span className="text-[10px] font-bold uppercase tracking-wider" style={{ color: hasIssue ? "#f87171" : "var(--text)" }}>
            {title}
          </span>
        </div>
        {annotationIdx != null && (
          <Badge n={annotationIdx} hasIssue={hasIssue} />
        )}
      </div>
      {children}
    </div>
  );
}
