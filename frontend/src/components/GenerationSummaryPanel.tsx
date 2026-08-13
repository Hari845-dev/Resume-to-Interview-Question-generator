"use client";

import { GenerationSummary } from "@/lib/api";

export default function GenerationSummaryPanel({ summary }: { summary: GenerationSummary }) {
  return (
    <div className="card">
      <strong>Generation Summary</strong>
      <div className="summary-grid">
        <div className="summary-item">
          <div className="metric-value">{summary.questions_requested}</div>
          <div className="metric-label">Questions Requested</div>
        </div>
        <div className="summary-item">
          <div className="metric-value">{summary.cached_questions}</div>
          <div className="metric-label">From Cache</div>
        </div>
        <div className="summary-item">
          <div className="metric-value">{summary.fresh_questions}</div>
          <div className="metric-label">Newly Generated</div>
        </div>
        <div className="summary-item">
          <div className="metric-value">{summary.cache_hit_rate}%</div>
          <div className="metric-label">Cache Hit Rate</div>
        </div>
        <div className="summary-item">
          <div className="metric-value">{summary.gemini_requests_made}</div>
          <div className="metric-label">Gemini Request{summary.gemini_requests_made !== 1 ? "s" : ""}</div>
        </div>
      </div>
    </div>
  );
}
