"use client";
import React, { useState, useRef } from "react";
import { UploadCloud, FileText, X, AlertCircle } from "lucide-react";
import type { Level } from "@/lib/types";

interface Props {
  onSubmit: (data: { title: string; jobQuery: string; level: Level; cvFile: File }) => void;
  isLoading: boolean;
}

const LEVEL_OPTIONS = [
  { value: "all", label: "Tất cả các trình độ (All Levels)" },
  { value: "intern", label: "Intern / Thực tập sinh" },
  { value: "fresher", label: "Fresher / Mới ra trường" },
  { value: "junior", label: "Junior / Cấp trung sơ cấp" },
  { value: "middle", label: "Middle / Cấp trung trung cấp" },
  { value: "senior", label: "Senior / Cấp cao" },
  { value: "tech_lead", label: "Tech Lead / Quản lý kỹ thuật" },
];

export default function CvUploadForm({ onSubmit, isLoading }: Props) {
  const [dragActive, setDragActive] = useState(false);
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [jobQuery, setJobQuery] = useState("");
  const [level, setLevel] = useState<Level>("all");
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const validateAndSetFile = (file: File) => {
    setError(null);
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setError("Hệ thống chỉ hỗ trợ định dạng file PDF.");
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError("Dung lượng file vượt quá giới hạn 10MB.");
      return;
    }
    setCvFile(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const handleRemoveFile = (e: React.MouseEvent) => {
    e.stopPropagation();
    setCvFile(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!cvFile) {
      setError("Vui lòng tải lên CV của bạn.");
      return;
    }
    if (!jobQuery.trim()) {
      setError("Vui lòng nhập công việc mong muốn.");
      return;
    }

    onSubmit({
      title: title.trim() || `${jobQuery} (${LEVEL_OPTIONS.find((o) => o.value === level)?.label.split(" / ")[0]})`,
      jobQuery: jobQuery.trim(),
      level,
      cvFile,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6 animate-fade-in-up">
      {/* Upload Zone */}
      <div className="space-y-2">
        <label className="text-sm font-semibold" style={{ color: "var(--text)" }}>
          Tải lên CV (PDF)
        </label>
        <div
          onDragEnter={handleDrag}
          onDragOver={handleDrag}
          onDragLeave={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`upload-zone ${dragActive ? "drag-over" : ""}`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf"
            onChange={handleFileChange}
            className="hidden"
          />

          {!cvFile ? (
            <div className="flex flex-col items-center gap-2 py-4">
              <UploadCloud size={40} style={{ color: "var(--primary-light)" }} />
              <p className="text-sm font-medium" style={{ color: "var(--text)" }}>
                Kéo thả file CV của bạn vào đây hoặc click để duyệt
              </p>
              <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                Chỉ chấp nhận file PDF dưới 10MB
              </p>
            </div>
          ) : (
            <div className="flex items-center justify-between p-4 rounded-xl" style={{ background: "rgba(255, 255, 255, 0.03)" }}>
              <div className="flex items-center gap-3 min-w-0">
                <div className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0" style={{ background: "rgba(99, 102, 241, 0.1)" }}>
                  <FileText size={20} style={{ color: "var(--primary-light)" }} />
                </div>
                <div className="text-left min-w-0">
                  <p className="text-sm font-semibold truncate" style={{ color: "var(--text)" }}>
                    {cvFile.name}
                  </p>
                  <p className="text-xs" style={{ color: "var(--text-muted)" }}>
                    {(cvFile.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={handleRemoveFile}
                className="p-1.5 rounded-lg hover:bg-white/10 text-red-400 transition-colors"
              >
                <X size={16} />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Query Inputs */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="space-y-2">
          <label className="text-sm font-semibold" style={{ color: "var(--text)" }}>
            Công việc mong muốn
          </label>
          <input
            type="text"
            required
            placeholder="Ví dụ: React Developer, Python Backend, Business Analyst..."
            value={jobQuery}
            onChange={(e) => setJobQuery(e.target.value)}
            className="input-dark"
          />
        </div>

        <div className="space-y-2">
          <label className="text-sm font-semibold" style={{ color: "var(--text)" }}>
            Level ứng tuyển
          </label>
          <select
            value={level}
            onChange={(e) => setLevel(e.target.value as Level)}
            className="select-dark"
          >
            {LEVEL_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="space-y-2">
        <label className="text-sm font-semibold" style={{ color: "var(--text)" }}>
          Tên phiên phân tích (Không bắt buộc)
        </label>
        <input
          type="text"
          placeholder="Mặc định: [Tên Công Việc] ([Cấp Độ])"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="input-dark"
        />
      </div>

      {error && (
        <div
          className="flex items-center gap-2 p-3 rounded-lg text-xs font-medium"
          style={{ background: "rgba(239, 68, 68, 0.08)", border: "1px solid rgba(239, 68, 68, 0.2)", color: "#f87171" }}
        >
          <AlertCircle size={14} className="shrink-0" />
          {error}
        </div>
      )}

      <button
        type="submit"
        disabled={isLoading || !cvFile || !jobQuery}
        className="btn-primary w-full py-3 flex items-center justify-center gap-2"
      >
        {isLoading ? (
          <>
            <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
            Đang khởi tạo phiên...
          </>
        ) : (
          "Bắt đầu Thu thập & Phân tích"
        )}
      </button>
    </form>
  );
}
