"use client";
import React, { useState } from "react";
import { FileText, Clock, Trash2, ChevronRight, BriefcaseBusiness, LogOut, User } from "lucide-react";
import type { Session } from "@/lib/types";
import { useAuth } from "@/contexts/AuthContext";
import { useRouter } from "next/navigation";

const LEVEL_LABELS: Record<string, string> = {
  intern: "Intern", fresher: "Fresher", junior: "Junior",
  middle: "Middle", senior: "Senior", tech_lead: "Tech Lead",
};

const STATUS_COLOR: Record<string, string> = {
  pending: "text-amber-400",
  processing: "text-sky-400 animate-pulse",
  completed: "text-emerald-400",
  failed: "text-red-400",
};

interface Props {
  sessions: Session[];
  activeSessionId?: string;
  onSelectSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
  onNewSession: () => void;
}

export default function SessionSidebar({
  sessions,
  activeSessionId,
  onSelectSession,
  onDeleteSession,
  onNewSession,
}: Props) {
  const { user, logout } = useAuth();
  const router = useRouter();
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    setDeletingId(id);
    await onDeleteSession(id);
    setDeletingId(null);
  };

  const handleLogout = () => {
    logout();
    router.push("/login");
  };

  const formatDate = (dateStr: string) => {
    const d = new Date(dateStr);
    return d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" });
  };

  return (
    <aside
      style={{ width: 260, minWidth: 260 }}
      className="h-screen flex flex-col border-r"
      style={{
        width: 260,
        minWidth: 260,
        background: "rgba(10, 10, 30, 0.95)",
        borderRight: "1px solid rgba(255,255,255,0.06)",
      }}
    >
      {/* Header */}
      <div className="p-4 border-b" style={{ borderColor: "rgba(255,255,255,0.06)" }}>
        <div className="flex items-center gap-2 mb-4">
          <div
            className="w-8 h-8 rounded-lg flex items-center justify-center"
            style={{ background: "linear-gradient(135deg, #6366f1, #0ea5e9)" }}
          >
            <BriefcaseBusiness size={16} className="text-white" />
          </div>
          <span className="font-bold text-sm gradient-text">JobFit AI</span>
        </div>
        <button
          onClick={onNewSession}
          className="btn-primary w-full text-sm py-2"
        >
          + Phiên mới
        </button>
      </div>

      {/* Session list */}
      <div className="flex-1 overflow-y-auto p-3 space-y-1">
        <p className="text-xs font-semibold px-2 mb-2" style={{ color: "var(--text-muted)", letterSpacing: "0.08em" }}>
          LỊCH SỬ PHÂN TÍCH
        </p>

        {sessions.length === 0 && (
          <div className="text-center py-8">
            <FileText size={32} className="mx-auto mb-2 opacity-20" />
            <p className="text-xs" style={{ color: "var(--text-muted)" }}>
              Chưa có phiên nào
            </p>
          </div>
        )}

        {Array.isArray(sessions) && sessions.map((session) => (
          <div
            key={session.id}
            onClick={() => onSelectSession(session.id)}
            className={`sidebar-item group relative ${activeSessionId === session.id ? "active" : ""}`}
          >
            <div className="flex items-start gap-2">
              <FileText size={14} className="mt-0.5 shrink-0" style={{ color: "var(--text-muted)" }} />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate" style={{ color: "var(--text)" }}>
                  {session.title}
                </p>
                <div className="flex items-center gap-2 mt-0.5">
                  <span className="text-xs" style={{ color: "var(--text-muted)" }}>
                    {LEVEL_LABELS[session.level]}
                  </span>
                  <span className="text-xs">·</span>
                  <span className={`text-xs font-medium ${STATUS_COLOR[session.status]}`}>
                    {session.status === "processing" ? "⟳ " : ""}
                    {session.total_jobs_found > 0 ? `${session.total_jobs_found} JD` : session.status}
                  </span>
                </div>
                <div className="flex items-center gap-1 mt-0.5" style={{ color: "var(--text-muted)" }}>
                  <Clock size={10} />
                  <span className="text-xs">{formatDate(session.created_at)}</span>
                </div>
              </div>
              <button
                onClick={(e) => handleDelete(e, session.id)}
                className="opacity-0 group-hover:opacity-100 p-1 rounded transition-opacity hover:text-red-400"
                style={{ color: "var(--text-muted)" }}
                disabled={deletingId === session.id}
              >
                <Trash2 size={12} />
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* User footer */}
      <div className="p-3 border-t" style={{ borderColor: "rgba(255,255,255,0.06)" }}>
        <div className="flex items-center gap-2 px-2 py-2">
          <div
            className="w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold"
            style={{ background: "rgba(99,102,241,0.2)", color: "#818cf8" }}
          >
            {user?.email?.[0]?.toUpperCase() || "U"}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs font-medium truncate">{user?.full_name || user?.email}</p>
          </div>
          <button
            onClick={handleLogout}
            className="p-1 rounded hover:text-red-400 transition-colors"
            style={{ color: "var(--text-muted)" }}
            title="Đăng xuất"
          >
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </aside>
  );
}
