"use client";
import React from "react";
import type { FilterState, Level } from "@/lib/types";
import { Filter, RotateCcw } from "lucide-react";

interface Props {
  filter: FilterState;
  onChange: (filter: FilterState) => void;
  availableSources: string[];
}

const LEVEL_LABELS: Record<string, string> = {
  intern: "Intern", fresher: "Fresher", junior: "Junior",
  middle: "Middle", senior: "Senior", tech_lead: "Tech Lead",
};

export default function FilterPanel({ filter, onChange, availableSources }: Props) {
  const toggleSource = (source: string) => {
    const nextSources = filter.sources.includes(source)
      ? filter.sources.filter((s) => s !== source)
      : [...filter.sources, source];
    onChange({ ...filter, sources: nextSources });
  };

  const toggleLevel = (level: Level) => {
    const nextLevels = filter.levels.includes(level)
      ? filter.levels.filter((l) => l !== level)
      : [...filter.levels, level];
    onChange({ ...filter, levels: nextLevels });
  };

  const handleScoreChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onChange({ ...filter, minScore: parseInt(e.target.value) || 0 });
  };

  const resetFilters = () => {
    onChange({ sources: [], levels: [], minScore: 0 });
  };

  const activeCount = filter.sources.length + filter.levels.length + (filter.minScore > 0 ? 1 : 0);

  return (
    <div
      className="glass rounded-2xl p-5"
      style={{
        background: "rgba(255, 255, 255, 0.02)",
        border: "1px solid rgba(255, 255, 255, 0.05)",
      }}
    >
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-sm flex items-center gap-2" style={{ color: "var(--text)" }}>
          <Filter size={14} style={{ color: "var(--primary-light)" }} />
          Bộ lọc tìm kiếm
          {activeCount > 0 && (
            <span
              className="text-xs px-2 py-0.5 rounded-full font-bold"
              style={{ background: "var(--primary)", color: "white" }}
            >
              {activeCount}
            </span>
          )}
        </h3>
        {activeCount > 0 && (
          <button
            onClick={resetFilters}
            className="text-xs flex items-center gap-1 hover:text-white transition-colors"
            style={{ color: "var(--text-muted)" }}
          >
            <RotateCcw size={10} /> Reset
          </button>
        )}
      </div>

      <div className="space-y-4">
        {/* Source Platform Filter */}
        {availableSources.length > 0 && (
          <div>
            <h4 className="text-xs font-semibold mb-2" style={{ color: "var(--text-muted)", letterSpacing: "0.05em" }}>
              NGUỒN TUYỂN DỤNG
            </h4>
            <div className="flex flex-wrap gap-1.5">
              {availableSources.map((source) => {
                const isActive = filter.sources.includes(source);
                return (
                  <button
                    key={source}
                    onClick={() => toggleSource(source)}
                    className="text-xs px-2.5 py-1 rounded-lg border transition-all"
                    style={{
                      background: isActive ? "rgba(99, 102, 241, 0.15)" : "transparent",
                      borderColor: isActive ? "var(--primary)" : "var(--border)",
                      color: isActive ? "#a5b4fc" : "var(--text-muted)",
                    }}
                  >
                    {source}
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Level Filter */}
        <div>
          <h4 className="text-xs font-semibold mb-2" style={{ color: "var(--text-muted)", letterSpacing: "0.05em" }}>
            LEVEL CÔNG VIỆC
          </h4>
          <div className="flex flex-wrap gap-1.5">
            <button
              onClick={() => onChange({ ...filter, levels: [] })}
              className="text-xs px-2.5 py-1 rounded-lg border transition-all"
              style={{
                background: filter.levels.length === 0 ? "rgba(245, 158, 11, 0.15)" : "transparent",
                borderColor: filter.levels.length === 0 ? "rgba(245, 158, 11, 0.5)" : "var(--border)",
                color: filter.levels.length === 0 ? "#fcd34d" : "var(--text-muted)",
              }}
            >
              Tất cả
            </button>
            {(Object.keys(LEVEL_LABELS) as Level[]).map((level) => {
              const isActive = filter.levels.includes(level);
              return (
                <button
                  key={level}
                  onClick={() => toggleLevel(level)}
                  className="text-xs px-2.5 py-1 rounded-lg border transition-all"
                  style={{
                    background: isActive ? "rgba(245, 158, 11, 0.12)" : "transparent",
                    borderColor: isActive ? "rgba(245, 158, 11, 0.5)" : "var(--border)",
                    color: isActive ? "#fcd34d" : "var(--text-muted)",
                  }}
                >
                  {LEVEL_LABELS[level]}
                </button>
              );
            })}
          </div>
        </div>

        {/* Match Score Filter */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <h4 className="text-xs font-semibold" style={{ color: "var(--text-muted)", letterSpacing: "0.05em" }}>
              % PHÙ HỢP TỐI THIỂU
            </h4>
            <span className="text-xs font-semibold" style={{ color: "var(--primary-light)" }}>
              {filter.minScore}%
            </span>
          </div>
          <input
            type="range"
            min="0"
            max="100"
            step="5"
            value={filter.minScore}
            onChange={handleScoreChange}
            className="w-full accent-indigo-500 h-1 bg-white/10 rounded-lg cursor-pointer appearance-none"
          />
        </div>
      </div>
    </div>
  );
}
