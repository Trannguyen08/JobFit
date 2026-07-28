"use client";
import React from "react";
import type { CrawlLog, Session } from "@/lib/types";
import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Loader2,
  Play,
  FileText,
  Search,
  Brain,
  Database,
  Zap,
} from "lucide-react";

interface Props {
  logs: CrawlLog[];
  status: string;
  pipelineStatus?: Session["pipeline_status"];
}

const SOURCE_LABELS: Record<string, string> = {
  topcv: "TopCV",
  itviec: "ITviec",
  careerviet: "CareerViet",
  vietnamworks: "VietnamWorks",
  remotive: "Remotive",
  jobicy: "Jobicy",
  arbeitnow: "Arbeitnow",
  remoteok: "RemoteOK",
};

const DEFAULT_SOURCES = Object.keys(SOURCE_LABELS);

const STATUS_LABELS = {
  pending: "Đang chờ...",
  running: "Đang thu thập...",
  success: "Hoàn tất",
  failed: "Lỗi",
  skipped: "Bỏ qua",
};

// Pipeline steps config
const PIPELINE_STEPS = [
  {
    key: "parsing_cv",
    label: "Phân tích CV",
    desc: "Đọc và trích xuất thông tin từ CV của bạn",
    icon: FileText,
    color: "#818cf8",
  },
  {
    key: "crawling",
    label: "Thu thập tin tuyển dụng",
    desc: "Quét đồng thời nhiều nền tảng tuyển dụng",
    icon: Search,
    color: "#38bdf8",
  },
  {
    key: "parsing_matching_jobs",
    label: "Phân tích & So khớp JD",
    desc: "AI phân tích từng tin và tính điểm phù hợp",
    icon: Brain,
    color: "#a78bfa",
  },
  {
    key: "storing_results",
    label: "Lưu & Xếp hạng kết quả",
    desc: "Sắp xếp kết quả theo độ phù hợp giảm dần",
    icon: Database,
    color: "#34d399",
  },
  {
    key: "completed",
    label: "Hoàn tất phân tích",
    desc: "Tất cả kết quả đã sẵn sàng để xem",
    icon: Zap,
    color: "#fbbf24",
  },
];

function getStepState(
  stepKey: string,
  currentStep: string,
  status: string
): "done" | "active" | "pending" | "failed" {
  if (status === "failed" && currentStep === stepKey) return "failed";
  if (currentStep === "completed") return "done";

  const stepOrder = PIPELINE_STEPS.map((s) => s.key);
  const currentIdx = stepOrder.indexOf(currentStep);
  const thisIdx = stepOrder.indexOf(stepKey);

  if (thisIdx < currentIdx) return "done";
  if (thisIdx === currentIdx) return "active";
  return "pending";
}

function sourceStatusIcon(status: keyof typeof STATUS_LABELS) {
  if (status === "running") return <Loader2 size={12} className="animate-spin" style={{ color: "#38bdf8" }} />;
  if (status === "success") return <CheckCircle2 size={12} style={{ color: "#34d399" }} />;
  if (status === "failed") return <AlertTriangle size={12} style={{ color: "#f87171" }} />;
  if (status === "skipped") return <Play size={12} style={{ color: "#fbbf24" }} />;
  return <Clock3 size={12} style={{ color: "#475569" }} />;
}

function normalizeSource(log: CrawlLog) {
  return (log.source_adapter || log.source_name || "").toLowerCase().replace(/\s+/g, "");
}

export default function CrawlProgress({ logs, status, pipelineStatus }: Props) {
  const info = typeof pipelineStatus?.info === "object" && pipelineStatus.info ? pipelineStatus.info : null;
  const currentStep = pipelineStatus?.current_step || info?.step || "";
  const currentMessage = info?.message || currentStep || "Đang xử lý...";

  const logBySource = new Map<string, CrawlLog>();
  logs.forEach((log) => {
    const key = normalizeSource(log);
    if (key) logBySource.set(key, log);
  });

  const sourceKeys = Array.from(new Set([...DEFAULT_SOURCES, ...Array.from(logBySource.keys())]));
  const sourceRows = sourceKeys.map((key) => {
    const log = logBySource.get(key);
    return {
      key,
      label: SOURCE_LABELS[key] || log?.source_name || key,
      status: (log?.status || "pending") as keyof typeof STATUS_LABELS,
      jobsFound: log?.jobs_found || 0,
      error: log?.error_message || "",
    };
  });

  const completedCount = sourceRows.filter((row) => ["success", "failed", "skipped"].includes(row.status)).length;
  const sourceProgress = sourceRows.length > 0 ? Math.round((completedCount / sourceRows.length) * 100) : 0;
  const progressPercent =
    typeof info?.progress_percent === "number"
      ? Math.max(sourceProgress, Math.min(100, Math.round(info.progress_percent)))
      : sourceProgress;

  const isActive = status === "processing" || status === "pending";

  return (
    <div
      className="rounded-2xl p-6 mb-6"
      style={{
        background: "rgba(255, 255, 255, 0.02)",
        border: "1px solid rgba(255, 255, 255, 0.06)",
        boxShadow: "0 10px 30px rgba(0, 0, 0, 0.2)",
      }}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-4 mb-5">
        <div className="min-w-0">
          <h3 className="font-semibold text-base" style={{ color: "var(--text)" }}>
            Tiến trình phân tích tuyển dụng
          </h3>
          <p className="text-xs mt-0.5 truncate max-w-xs" style={{ color: "var(--text-muted)" }}>
            {isActive ? currentMessage : "Đã hoàn tất phân tích."}
          </p>
        </div>
        <div className="text-right shrink-0">
          <span className="text-lg font-bold gradient-text">{progressPercent}%</span>
          {info?.step_index && info?.total_steps && (
            <p className="text-[10px] mt-0.5" style={{ color: "var(--text-muted)" }}>
              Bước {info.step_index}/{info.total_steps}
            </p>
          )}
        </div>
      </div>

      {/* Overall Progress Bar */}
      <div className="w-full h-1.5 rounded-full mb-6 overflow-hidden" style={{ background: "rgba(255, 255, 255, 0.05)" }}>
        <div
          className="h-full rounded-full transition-all duration-700 ease-out"
          style={{
            width: `${progressPercent}%`,
            background: "linear-gradient(90deg, var(--primary), var(--secondary))",
            boxShadow: isActive ? "0 0 10px rgba(99,102,241,0.5)" : "none",
          }}
        />
      </div>

      {/* Pipeline Steps Timeline */}
      <div className="relative mb-6">
        {/* Connector line */}
        <div
          className="absolute top-5 left-5 right-5 h-0.5"
          style={{ background: "rgba(255,255,255,0.06)", zIndex: 0 }}
        />
        <div className="relative flex justify-between">
          {PIPELINE_STEPS.map((step) => {
            const state = getStepState(step.key, currentStep, status === "failed" ? "failed" : "ok");
            const Icon = step.icon;
            const isDone = state === "done";
            const isStepActive = state === "active";
            const isFailed = state === "failed";

            return (
              <div key={step.key} className="flex flex-col items-center gap-2" style={{ flex: 1 }}>
                {/* Step icon */}
                <div
                  className="relative z-10 w-10 h-10 rounded-full flex items-center justify-center transition-all duration-500"
                  style={{
                    background: isDone
                      ? `rgba(${step.color.replace("#", "").match(/.{2}/g)?.map((h) => parseInt(h, 16)).join(",")}, 0.15)`
                      : isStepActive
                      ? `rgba(${step.color.replace("#", "").match(/.{2}/g)?.map((h) => parseInt(h, 16)).join(",")}, 0.2)`
                      : isFailed
                      ? "rgba(239,68,68,0.15)"
                      : "rgba(255,255,255,0.03)",
                    border: `1.5px solid ${
                      isDone
                        ? step.color
                        : isStepActive
                        ? step.color
                        : isFailed
                        ? "#ef4444"
                        : "rgba(255,255,255,0.08)"
                    }`,
                    boxShadow: isStepActive ? `0 0 16px ${step.color}40` : "none",
                  }}
                >
                  {isStepActive ? (
                    <Loader2 size={16} className="animate-spin" style={{ color: step.color }} />
                  ) : isFailed ? (
                    <AlertTriangle size={16} style={{ color: "#f87171" }} />
                  ) : (
                    <Icon
                      size={16}
                      style={{
                        color: isDone ? step.color : "rgba(255,255,255,0.2)",
                      }}
                    />
                  )}
                </div>

                {/* Step label */}
                <div className="text-center px-1">
                  <p
                    className="text-[10px] font-semibold leading-tight"
                    style={{
                      color: isDone || isStepActive ? "var(--text)" : "rgba(255,255,255,0.2)",
                    }}
                  >
                    {step.label}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Source Status Grid */}
      <div>
        <p className="text-[10px] font-semibold uppercase tracking-widest mb-3" style={{ color: "rgba(255,255,255,0.25)" }}>
          Nguồn dữ liệu
        </p>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          {sourceRows.map((row) => {
            const isRunning = row.status === "running";
            const isSuccess = row.status === "success";
            const isFailed = row.status === "failed";

            return (
              <div
                key={row.key}
                className="flex items-center justify-between p-2.5 rounded-xl border transition-all duration-300"
                style={{
                  background: isRunning
                    ? "rgba(56,189,248,0.05)"
                    : isSuccess
                    ? "rgba(52,211,153,0.03)"
                    : isFailed
                    ? "rgba(248,113,113,0.04)"
                    : "rgba(255,255,255,0.01)",
                  borderColor: isRunning
                    ? "rgba(56,189,248,0.2)"
                    : isSuccess
                    ? "rgba(52,211,153,0.15)"
                    : isFailed
                    ? "rgba(248,113,113,0.2)"
                    : "rgba(255,255,255,0.05)",
                }}
                title={row.error || undefined}
              >
                <div className="min-w-0">
                  <p className="text-[11px] font-semibold truncate" style={{ color: "var(--text)" }}>
                    {row.label}
                  </p>
                  <p
                    className="text-[9px] mt-0.5 font-medium truncate"
                    style={{
                      color: isSuccess && row.jobsFound > 0 ? "#34d399" : "var(--text-muted)",
                    }}
                  >
                    {isSuccess && row.jobsFound > 0
                      ? `${row.jobsFound} tin`
                      : STATUS_LABELS[row.status]}
                  </p>
                </div>
                <div className="shrink-0 ml-2">{sourceStatusIcon(row.status)}</div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
