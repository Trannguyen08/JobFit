"use client";
import React from "react";
import type { CrawlLog } from "@/lib/types";
import { Loader2, CheckCircle2, AlertTriangle, Play } from "lucide-react";

interface Props {
  logs: CrawlLog[];
  status: string;
}

const STATUS_ICONS = {
  running: <Loader2 size={14} className="animate-spin text-sky-400" />,
  success: <CheckCircle2 size={14} className="text-emerald-400" />,
  failed: <AlertTriangle size={14} className="text-red-400" />,
  skipped: <Play size={14} className="text-amber-400" />, // disabled adapters
};

const STATUS_LABELS = {
  running: "Đang thu thập...",
  success: "Hoàn tất",
  failed: "Lỗi",
  skipped: "Bỏ qua (Disabled)",
};

export default function CrawlProgress({ logs, status }: Props) {
  const activeLogs = logs.filter((log) => log.status === "running");
  const completedLogs = logs.filter((log) => log.status === "success" || log.status === "skipped");
  const failedLogs = logs.filter((log) => log.status === "failed");

  const total = logs.length || 4; // default to 4 sources if logs not loaded yet
  const completedCount = completedLogs.length + failedLogs.length;
  const progressPercent = total > 0 ? Math.round((completedCount / total) * 100) : 0;

  return (
    <div
      className="glass-card rounded-2xl p-6 mb-6"
      style={{
        background: "rgba(255, 255, 255, 0.03)",
        border: "1px solid rgba(255, 255, 255, 0.06)",
        boxShadow: "0 10px 30px rgba(0, 0, 0, 0.2)",
      }}
    >
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="font-semibold text-base" style={{ color: "var(--text)" }}>
            Tiến trình phân tích tuyển dụng
          </h3>
          <p className="text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>
            {status === "processing"
              ? `Hệ thống đang thu thập và phân tích tin tuyển dụng từ các nguồn...`
              : `Hoàn thành phân tích.`}
          </p>
        </div>
        <div className="text-right shrink-0">
          <span className="text-sm font-bold gradient-text">{progressPercent}%</span>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="w-full h-2 rounded-full mb-5 overflow-hidden" style={{ background: "rgba(255, 255, 255, 0.05)" }}>
        <div
          className="h-full rounded-full transition-all duration-500 ease-out"
          style={{
            width: `${progressPercent}%`,
            background: "linear-gradient(90deg, var(--primary), var(--secondary))",
          }}
        />
      </div>

      {/* Source Statuses */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
        {logs.map((log) => (
          <div
            key={log.id}
            className="flex items-center justify-between p-3 rounded-xl border transition-all"
            style={{
              background: "rgba(255, 255, 255, 0.01)",
              borderColor: log.status === "running" ? "rgba(99, 102, 241, 0.2)" : "var(--border)",
            }}
          >
            <div className="min-w-0">
              <p className="text-xs font-semibold truncate" style={{ color: "var(--text)" }}>
                {log.source_name}
              </p>
              <p className="text-[10px] mt-0.5 font-medium" style={{ color: "var(--text-muted)" }}>
                {log.status === "success" && log.jobs_found > 0
                  ? `Tìm thấy ${log.jobs_found} tin`
                  : STATUS_LABELS[log.status]}
              </p>
            </div>
            <div className="shrink-0 ml-2">
              {STATUS_ICONS[log.status] || STATUS_ICONS.running}
            </div>
          </div>
        ))}

        {logs.length === 0 && (
          // Default placeholder log display
          ["TopCV", "ITviec", "CareerViet", "VietnamWorks"].map((src, idx) => (
            <div
              key={idx}
              className="flex items-center justify-between p-3 rounded-xl border"
              style={{
                background: "rgba(255, 255, 255, 0.01)",
                borderColor: "var(--border)",
              }}
            >
              <div>
                <p className="text-xs font-semibold" style={{ color: "var(--text)" }}>
                  {src}
                </p>
                <p className="text-[10px] mt-0.5 font-medium" style={{ color: "var(--text-muted)" }}>
                  Đang đợi...
                </p>
              </div>
              <div className="shrink-0">
                <Loader2 size={14} className="animate-spin text-sky-400" />
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
