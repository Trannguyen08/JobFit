"use client";
import React, { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { useAuth } from "@/contexts/AuthContext";
import { BriefcaseBusiness, Mail, Lock, User, AlertCircle } from "lucide-react";

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (password !== passwordConfirm) {
      setError("Mật khẩu xác nhận không khớp.");
      return;
    }

    setIsLoading(true);
    try {
      await register(email, password, fullName);
      router.push("/");
    } catch (err: any) {
      const data = err.response?.data;
      const errMsg = data?.email?.[0] || data?.password?.[0] || data?.detail || "Đăng ký thất bại. Vui lòng kiểm tra lại thông tin.";
      setError(errMsg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div
        className="w-full max-w-md rounded-3xl p-8"
        style={{
          background: "rgba(255, 255, 255, 0.02)",
          border: "1px solid rgba(255, 255, 255, 0.05)",
          backdropFilter: "blur(20px)",
        }}
      >
        <div className="flex flex-col items-center mb-6">
          <div
            className="w-12 h-12 rounded-2xl flex items-center justify-center mb-3 animate-pulse-glow"
            style={{ background: "linear-gradient(135deg, #6366f1, #0ea5e9)" }}
          >
            <BriefcaseBusiness size={24} className="text-white" />
          </div>
          <h1 className="text-2xl font-bold gradient-text">Đăng ký tài khoản</h1>
          <p className="text-xs mt-1" style={{ color: "var(--text-muted)" }}>
            Bắt đầu phân tích CV và tìm cơ hội việc làm tốt nhất ngay hôm nay.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold" style={{ color: "var(--text-muted)" }}>
              Họ và tên
            </label>
            <div className="relative">
              <User size={16} className="absolute left-3.5 top-3.5" style={{ color: "var(--text-muted)" }} />
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Nguyễn Văn A"
                className="input-dark pl-11"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold" style={{ color: "var(--text-muted)" }}>
              Email
            </label>
            <div className="relative">
              <Mail size={16} className="absolute left-3.5 top-3.5" style={{ color: "var(--text-muted)" }} />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="email@example.com"
                className="input-dark pl-11"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold" style={{ color: "var(--text-muted)" }}>
              Mật khẩu
            </label>
            <div className="relative">
              <Lock size={16} className="absolute left-3.5 top-3.5" style={{ color: "var(--text-muted)" }} />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Tối thiểu 8 ký tự"
                className="input-dark pl-11"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold" style={{ color: "var(--text-muted)" }}>
              Xác nhận mật khẩu
            </label>
            <div className="relative">
              <Lock size={16} className="absolute left-3.5 top-3.5" style={{ color: "var(--text-muted)" }} />
              <input
                type="password"
                required
                value={passwordConfirm}
                onChange={(e) => setPasswordConfirm(e.target.value)}
                placeholder="Nhập lại mật khẩu"
                className="input-dark pl-11"
              />
            </div>
          </div>

          {error && (
            <div
              className="flex items-center gap-2 p-3 rounded-xl text-xs font-medium"
              style={{ background: "rgba(239, 68, 68, 0.08)", border: "1px solid rgba(239, 68, 68, 0.2)", color: "#f87171" }}
            >
              <AlertCircle size={14} className="shrink-0" />
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={isLoading}
            className="btn-primary w-full py-3 flex items-center justify-center gap-2"
          >
            {isLoading ? (
              <>
                <span className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                Đang tạo tài khoản...
              </>
            ) : (
              "Đăng ký"
            )}
          </button>
        </form>

        <p className="text-center text-xs mt-6" style={{ color: "var(--text-muted)" }}>
          Đã có tài khoản?{" "}
          <Link href="/login" className="font-semibold hover:underline" style={{ color: "var(--primary-light)" }}>
            Đăng nhập
          </Link>
        </p>
      </div>
    </div>
  );
}
