"use client";
import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { sessionApi } from "@/lib/api";
import type { Session, Level } from "@/lib/types";
import SessionSidebar from "@/components/SessionSidebar";
import CvUploadForm from "@/components/CvUploadForm";
import { HelpCircle, Sparkles, BrainCircuit } from "lucide-react";

export default function Home() {
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const [sessions, setSessions] = useState<Session[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Auth Guard
  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    }
  }, [user, authLoading, router]);

  // Load Session History
  const fetchSessions = async () => {
    try {
      const { data } = await sessionApi.list();
      if (Array.isArray(data)) {
        setSessions(data);
      } else if (data && typeof data === "object" && "results" in data && Array.isArray(data.results)) {
        setSessions(data.results);
      } else {
        setSessions([]);
      }
    } catch (err) {
      console.error("Failed to load sessions:", err);
      setSessions([]);
    } finally {
      setSessionsLoading(false);
    }
  };

  useEffect(() => {
    if (user) {
      fetchSessions();
    }
  }, [user]);

  const handleSelectSession = (id: string) => {
    router.push(`/results/${id}`);
  };

  const handleDeleteSession = async (id: string) => {
    try {
      await sessionApi.delete(id);
      setSessions((prev) => prev.filter((s) => s.id !== id));
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleNewSessionSubmit = async (formDataPayload: {
    title: string;
    jobQuery: string;
    level: Level;
    cvFile: File;
  }) => {
    setIsSubmitting(true);
    try {
      const form = new FormData();
      form.append("title", formDataPayload.title);
      form.append("job_query", formDataPayload.jobQuery);
      form.append("level", formDataPayload.level);
      form.append("cv_file", formDataPayload.cvFile);

      const { data: newSession } = await sessionApi.create(form);
      // Immediately add to local state
      setSessions((prev) => [newSession, ...prev]);
      // Redirect to results detail
      router.push(`/results/${newSession.id}`);
    } catch (err) {
      console.error("Failed to create session:", err);
      alert("Đã xảy ra lỗi khi tạo phiên phân tích. Vui lòng thử lại.");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (authLoading || (!user && !authLoading)) {
    return (
      <div className="h-screen w-screen flex items-center justify-center">
        <div className="w-8 h-8 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Session History Sidebar */}
      <SessionSidebar
        sessions={sessions}
        onSelectSession={handleSelectSession}
        onDeleteSession={handleDeleteSession}
        onNewSession={() => router.push("/")}
      />

      {/* Main Form Dashboard */}
      <main className="flex-1 overflow-y-auto px-6 py-12 md:px-12 lg:px-24">
        <div className="max-w-2xl mx-auto space-y-8">
          {/* Hero heading */}
          <div className="text-center md:text-left">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold mb-3" style={{ background: "rgba(99,102,241,0.1)", color: "#a5b4fc", border: "1px solid rgba(99,102,241,0.2)" }}>
              <BrainCircuit size={12} />
              AI Recruiting Intelligent Assistant
            </div>
            <h1 className="text-4xl font-extrabold tracking-tight md:text-5xl" style={{ color: "var(--text)" }}>
              Tìm Kiếm & Phân Tích <br />
              <span className="gradient-text">Tin Tuyển Dụng Với AI</span>
            </h1>
            <p className="text-sm mt-3 leading-relaxed max-w-lg" style={{ color: "var(--text-muted)" }}>
              Tải CV của bạn lên, chọn vị trí công việc và cấp độ mong muốn. AI của JobFit sẽ quét các nguồn tin tuyển dụng, chấm điểm độ phù hợp và đề xuất các chỉnh sửa CV cụ thể cho từng JD.
            </p>
          </div>

          {/* Form wrapper */}
          <div
            className="glass rounded-3xl p-6 md:p-8"
            style={{
              background: "rgba(255, 255, 255, 0.015)",
              border: "1px solid rgba(255, 255, 255, 0.04)",
              boxShadow: "0 20px 50px rgba(0,0,0,0.3)",
            }}
          >
            <CvUploadForm onSubmit={handleNewSessionSubmit} isLoading={isSubmitting} />
          </div>

          {/* Features highlight */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-4">
            <div className="p-4 rounded-2xl glass-card" style={{ cursor: "default" }}>
              <div className="w-8 h-8 rounded-lg flex items-center justify-center mb-3" style={{ background: "rgba(14,165,233,0.1)", color: "#38bdf8" }}>
                <Sparkles size={16} />
              </div>
              <h3 className="text-sm font-bold mb-1">Crawl đa nền tảng</h3>
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Tìm kiếm cơ hội từ TopCV, ITviec, CareerViet và VietnamWorks song song.
              </p>
            </div>
            <div className="p-4 rounded-2xl glass-card" style={{ cursor: "default" }}>
              <div className="w-8 h-8 rounded-lg flex items-center justify-center mb-3" style={{ background: "rgba(99,102,241,0.1)", color: "#a5b4fc" }}>
                <BrainCircuit size={16} />
              </div>
              <h3 className="text-sm font-bold mb-1">Semantic Matching</h3>
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Phân tích sâu ngữ nghĩa CV và JD để xếp hạng độ tương thích thực tế.
              </p>
            </div>
            <div className="p-4 rounded-2xl glass-card" style={{ cursor: "default" }}>
              <div className="w-8 h-8 rounded-lg flex items-center justify-center mb-3" style={{ background: "rgba(245,158,11,0.1)", color: "#f59e0b" }}>
                <HelpCircle size={16} />
              </div>
              <h3 className="text-sm font-bold mb-1">Gợi ý sửa CV</h3>
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Nhận feedback ATS, từ khóa thiếu và cách sửa CV để tăng tỉ lệ đậu.
              </p>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
