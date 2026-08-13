"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, getUser } from "@/lib/api";

export default function DashboardPage() {
  const router = useRouter();
  const [metrics, setMetrics] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getUser()) { router.push("/login"); return; }
    api.getDashboard()
      .then(setMetrics)
      .catch((e) => setError(e.message));
  }, [router]);

  if (!metrics && !error) return <p style={{ color: "var(--muted)" }}>Loading dashboard...</p>;
  if (error) return <div className="error">{error}</div>;

  const m = metrics!;
  const history = (m.session_history as Record<string, unknown>[]) || [];

  return (
    <>
      <div className="hero">
        <h1>Performance Dashboard</h1>
        <p>
          AI is used only where personalization creates real value — resume grounding, JD matching,
          and answer feedback. Reusable skill questions come from our cached question bank.
        </p>
      </div>

      <div className="grid-3">
        {([
          ["Total Sessions", m.total_sessions],
          ["Questions Attempted", m.questions_attempted],
          ["Average Score", `${m.average_score}%`],
          ["Technical Score", `${m.technical_score}%`],
          ["HR Score", `${m.hr_score}%`],
          ["Quiz Score", `${m.quiz_score}%`],
          ["Aptitude Score", `${m.aptitude_score}%`],
          ["Cache Hit Rate", `${m.cache_hit_rate}%`],
          ["Cached Questions", m.cached_questions],
          ["Fresh Questions", m.fresh_questions],
          ["Gemini Requests", m.gemini_requests],
        ] as [string, unknown][]).map(([label, val]) => (
          <div className="card" key={label}>
            <div className="metric-label">{label}</div>
            <div className="metric-value">{String(val)}</div>
          </div>
        ))}
      </div>

      <div className="grid-2" style={{ marginTop: 20 }}>
        <div className="card">
          <h3>Strong Skills</h3>
          <div style={{ marginTop: 12 }}>
            {((m.strong_skills as string[]) || []).length ? (
              (m.strong_skills as string[]).map((s) => <span key={s} className="tag">{s}</span>)
            ) : (
              <p style={{ color: "var(--muted)" }}>Complete interviews to see strong skills</p>
            )}
          </div>
        </div>
        <div className="card">
          <h3>Weak Skills</h3>
          <div style={{ marginTop: 12 }}>
            {((m.weak_skills as string[]) || []).length ? (
              (m.weak_skills as string[]).map((s) => <span key={s} className="tag">{s}</span>)
            ) : (
              <p style={{ color: "var(--muted)" }}>Complete interviews to identify weak areas</p>
            )}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 20 }}>
        <h3>Session History</h3>
        {history.length === 0 ? (
          <p style={{ color: "var(--muted)", marginTop: 12 }}>
            No sessions yet. <Link href="/interview">Start an interview</Link>
          </p>
        ) : (
          <table style={{ width: "100%", marginTop: 12, borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ textAlign: "left", color: "var(--muted)", fontSize: 13 }}>
                <th style={{ padding: 8 }}>Mode</th>
                <th>Status</th>
                <th>Score</th>
                <th>Started</th>
              </tr>
            </thead>
            <tbody>
              {history.map((s) => (
                <tr key={String(s.session_id)} style={{ borderTop: "1px solid var(--border)" }}>
                  <td style={{ padding: 8 }}>{String(s.mode)}</td>
                  <td><span className="badge badge-info">{String(s.status)}</span></td>
                  <td>{s.overall_score != null ? `${s.overall_score}%` : "—"}</td>
                  <td style={{ fontSize: 13, color: "var(--muted)" }}>{String(s.started_at || "")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="grid-3" style={{ marginTop: 20 }}>
        <Link href="/resume" className="card" style={{ textDecoration: "none", color: "inherit" }}>
          <h4>Upload Resume</h4>
          <p style={{ color: "var(--muted)", fontSize: 14 }}>Parse and cache structured profile</p>
        </Link>
        <Link href="/interview" className="card" style={{ textDecoration: "none", color: "inherit" }}>
          <h4>AI Interview</h4>
          <p style={{ color: "var(--muted)", fontSize: 14 }}>Personalized grounded questions</p>
        </Link>
        <Link href="/aptitude" className="card" style={{ textDecoration: "none", color: "inherit" }}>
          <h4>Aptitude Test</h4>
          <p style={{ color: "var(--muted)", fontSize: 14 }}>Static bank — zero AI calls</p>
        </Link>
      </div>
    </>
  );
}
