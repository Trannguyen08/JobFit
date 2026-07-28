"use client";
import React, { useEffect, useState, useRef, useCallback } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { sessionApi } from "@/lib/api";
import type { Session, JobPosting, FilterState, Level } from "@/lib/types";

import SessionSidebar from "@/components/SessionSidebar";
import CrawlProgress from "@/components/CrawlProgress";
import FilterPanel from "@/components/FilterPanel";
import JobCard from "@/components/JobCard";
import FeedbackModal from "@/components/FeedbackModal";
import { AlertCircle, ArrowLeft, Loader2, RefreshCw } from "lucide-react";

export default function ResultsPage() {
  const params = useParams();
  const router = useRouter();
  const { user, loading: authLoading } = useAuth();
  const sessionId = params.sessionId as string;

  const [sessions, setSessions] = useState<Session[]>([]);
  const [sessionDetail, setSessionDetail] = useState<Session | null>(null);
  const [postings, setPostings] = useState<JobPosting[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Modal feedback state
  const [selectedPosting, setSelectedPosting] = useState<JobPosting | null>(null);

  // Filtering state
  const [filter, setFilter] = useState<FilterState>({
    sources: [],
    levels: [],
    minScore: 0,
  });

  const pollIntervalRef = useRef<NodeJS.Timeout | null>(null);

  // Redirect to login if unauthenticated
  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    }
  }, [user, authLoading, router]);

  // Load list of sessions (sidebar)
  const fetchSessionHistory = async () => {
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
      console.error("Failed to load session history:", err);
      setSessions([]);
    }
  };

  // Fetch session status and results
  const fetchDetails = useCallback(async () => {
    if (!sessionId) return;
    try {
      const { data: details } = await sessionApi.statusDetail(sessionId);
      setSessionDetail(details);

      if (details.status === "completed" || details.status === "failed") {
        // Stop polling if completed/failed
        if (pollIntervalRef.current) {
          clearInterval(pollIntervalRef.current);
          pollIntervalRef.current = null;
        }
        // Load actual results
        const { data: results } = await sessionApi.results(sessionId);
        const postingsData = Array.isArray(results)
          ? results
          : results && typeof results === "object" && "results" in results && Array.isArray((results as any).results)
          ? (results as any).results
          : [];
        // Inject cv_profile from session into each posting for FeedbackModal
        const enriched = postingsData.map((p: JobPosting) => ({
          ...p,
          cv_profile: details.cv_profile ?? undefined,
        }));
        setPostings(enriched);
      } else {
        // Still processing — fetch partial results if any
        const { data: results } = await sessionApi.results(sessionId);
        const postingsData = Array.isArray(results)
          ? results
          : results && typeof results === "object" && "results" in results && Array.isArray((results as any).results)
          ? (results as any).results
          : [];
        const enriched = postingsData.map((p: JobPosting) => ({
          ...p,
          cv_profile: details.cv_profile ?? undefined,
        }));
        setPostings(enriched);
      }
    } catch (err: any) {
      console.error("Failed to fetch session detail:", err);
      setError("Không thể tải thông tin phiên phân tích này.");
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  // Init
  useEffect(() => {
    if (user && sessionId) {
      setLoading(true);
      setError(null);
      fetchSessionHistory();
      fetchDetails();

      // Start polling
      if (pollIntervalRef.current) clearInterval(pollIntervalRef.current);
      pollIntervalRef.current = setInterval(() => {
        fetchDetails();
      }, 3000);
    }

    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, [user, sessionId, fetchDetails]);

  const handleDeleteSession = async (id: string) => {
    try {
      await sessionApi.delete(id);
      setSessions((prev) => prev.filter((s) => s.id !== id));
      if (id === sessionId) {
        router.push("/");
      }
    } catch (err) {
      console.error("Failed to delete session:", err);
    }
  };

  const handleSelectSession = (id: string) => {
    router.push(`/results/${id}`);
  };

  // Filter logic
  const availableSources = Array.from(new Set(postings.map((p) => p.parsed_json?.source_platform || p.source_name))).filter(Boolean);

  const filteredPostings = postings.filter((p) => {
    const jd = p.parsed_json;
    const match = p.match;
    const score = match?.match_score ?? 0;

    if (filter.sources.length > 0 && !filter.sources.includes(jd?.source_platform || p.source_name)) {
      return false;
    }
    if (filter.levels.length > 0 && !filter.levels.includes(jd?.level)) {
      return false;
    }
    if (score < filter.minScore) {
      return false;
    }
    return true;
  });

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
        activeSessionId={sessionId}
        onSelectSession={handleSelectSession}
        onDeleteSession={handleDeleteSession}
        onNewSession={() => router.push("/")}
      />

      {/* Main Results View */}
      <main className="flex-1 overflow-y-auto bg-slate-950/20">
        <div className="p-6 md:p-8 lg:p-10 max-w-6xl mx-auto space-y-6">
          {/* Header row */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <button
                onClick={() => router.push("/")}
                className="btn-ghost p-2 rounded-lg"
                title="Quay lại"
              >
                <ArrowLeft size={16} />
              </button>
              <div>
                <h1 className="text-xl font-bold" style={{ color: "var(--text)" }}>
                  {sessionDetail?.title || "Đang tải..."}
                </h1>
                <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                  Từ khóa: <span className="font-semibold">{sessionDetail?.job_query}</span> · Level:{" "}
                  <span className="font-semibold text-amber-400 capitalize">{sessionDetail?.level}</span>
                </p>
              </div>
            </div>

            {sessionDetail?.status === "processing" && (
              <div
                className="flex items-center gap-2 px-3 py-1.5 rounded-full text-xs font-semibold"
                style={{ background: "rgba(14,165,233,0.1)", color: "#38bdf8", border: "1px solid rgba(14,165,233,0.2)" }}
              >
                <Loader2 size={12} className="animate-spin" />
                Hệ thống đang quét tin...
              </div>
            )}
          </div>

          {error && (
            <div
              className="flex items-center gap-2 p-4 rounded-xl text-sm"
              style={{ background: "rgba(239, 68, 68, 0.08)", border: "1px solid rgba(239, 68, 68, 0.2)", color: "#f87171" }}
            >
              <AlertCircle size={16} />
              {error}
            </div>
          )}


          {/* Crawl Progress Panel — shown during processing AND briefly after completion */}
          {sessionDetail && (sessionDetail.status === "processing" || sessionDetail.status === "pending") && (
            <CrawlProgress
              logs={sessionDetail.crawl_logs || []}
              status={sessionDetail.status}
              pipelineStatus={sessionDetail.pipeline_status}
            />
          )}


          {/* Core Dashboard Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 items-start">
            {/* Filter sidebar */}
            <div className="lg:col-span-1">
              <FilterPanel
                filter={filter}
                onChange={setFilter}
                availableSources={availableSources}
              />
            </div>

            {/* Job Posting cards listing */}
            <div className="lg:col-span-3 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold" style={{ color: "var(--text-muted)" }}>
                  KẾT QUẢ PHÙ HỢP ({filteredPostings.length} / {postings.length})
                </h2>
                <button
                  onClick={fetchDetails}
                  className="p-1.5 rounded hover:bg-white/5 transition-colors"
                  style={{ color: "var(--text-muted)" }}
                  title="Tải lại kết quả"
                >
                  <RefreshCw size={14} />
                </button>
              </div>

              {loading && postings.length === 0 ? (
                <div className="flex flex-col items-center justify-center py-20">
                  <Loader2 size={36} className="animate-spin mb-4" style={{ color: "var(--primary)" }} />
                  <p className="text-sm" style={{ color: "var(--text-muted)" }}>
                    Đang tìm kiếm cơ hội tuyển dụng phù hợp...
                  </p>
                </div>
              ) : filteredPostings.length === 0 ? (
                <div
                  className="rounded-2xl p-12 text-center border"
                  style={{ background: "rgba(255, 255, 255, 0.01)", borderColor: "var(--border)" }}
                >
                  <AlertCircle size={32} className="mx-auto mb-3 opacity-30" />
                  <p className="text-sm font-medium" style={{ color: "var(--text)" }}>
                    Không có tin tuyển dụng nào khớp bộ lọc.
                  </p>
                  <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
                    Thử thay đổi bộ lọc hoặc tăng giảm từ khóa ở sidebar.
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 gap-4">
                  {filteredPostings.map((posting, index) => (
                    <JobCard
                      key={posting.id}
                      posting={posting}
                      rank={index + 1}
                      onClick={() => setSelectedPosting(posting)}
                      animDelay={index * 50}
                    />
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </main>

      {/* CV feedback details modal overlay */}
      {selectedPosting && (
        <FeedbackModal
          posting={selectedPosting}
          cvProfile={sessionDetail?.cv_profile}
          onClose={() => setSelectedPosting(null)}
        />
      )}
    </div>
  );
}
