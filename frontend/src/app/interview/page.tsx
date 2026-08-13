"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, GenerationSummary, getUser } from "@/lib/api";
import GenerationSummaryPanel from "@/components/GenerationSummaryPanel";

export default function InterviewPage() {
  const router = useRouter();
  const [step, setStep] = useState<"setup" | "interview" | "done">("setup");
  const [summary, setSummary] = useState<GenerationSummary | null>(null);
  const [questions, setQuestions] = useState<Record<string, unknown>[]>([]);
  const [sessionId, setSessionId] = useState("");
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState<Record<string, unknown> | null>(null);
  const [showWhy, setShowWhy] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [mode, setMode] = useState("job_specific");
  const [hasResume, setHasResume] = useState(false);

  useEffect(() => {
    if (!getUser()) router.push("/login");
    setHasResume(!!localStorage.getItem("resume_hash"));
  }, [router]);

  async function startInterview() {
    const rh = localStorage.getItem("resume_hash");
    if (!rh) { setError("Upload a resume first."); return; }
    const jh = localStorage.getItem("jd_hash");
    setLoading(true);
    setError("");
    try {
      const res = await api.generateInterview({
        resume_hash: rh,
        jd_hash: mode === "job_specific" ? jh : null,
        mode,
        total_questions: 10,
      });
      setQuestions(res.questions);
      setSummary(res.generation_summary);
      const session = await api.createSession({
        resume_hash: rh,
        jd_hash: jh,
        mode,
        questions: res.questions,
        generation_summary: res.generation_summary,
      });
      setSessionId(session.session_id);
      setStep("interview");
      setCurrentIdx(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start");
    } finally {
      setLoading(false);
    }
  }

  async function submitAnswer() {
    if (!sessionId || !questions[currentIdx]) return;
    setLoading(true);
    try {
      const q = questions[currentIdx];
      const res = await api.submitAnswer(sessionId, String(q.question_id), answer);
      setFeedback(res.feedback);
      if (currentIdx + 1 >= questions.length) {
        setStep("done");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submit failed");
    } finally {
      setLoading(false);
    }
  }

  function nextQuestion() {
    setFeedback(null);
    setAnswer("");
    setShowWhy(false);
    setCurrentIdx((i) => i + 1);
  }

  const q = questions[currentIdx];
  const evidence = q?.evidence as Record<string, unknown> | undefined;

  return (
    <>
      <h1>AI Interview</h1>
      <p style={{ color: "var(--muted)", marginBottom: 24 }}>
        Three-layer question engine: resume-specific + skill cache + batched Gemini generation.
      </p>

      {error && <div className="error">{error}</div>}

      {step === "setup" && (
        <div className="card">
          <div className="form-group">
            <label>Interview Mode</label>
            <select value={mode} onChange={(e) => setMode(e.target.value)}>
              <option value="job_specific">Job-Specific Interview</option>
              <option value="self_based">Self-Based Interview</option>
            </select>
          </div>
          <button className="btn btn-primary" onClick={startInterview} disabled={loading}>
            {loading ? "Generating questions..." : "Generate & Start Interview"}
          </button>
          {!hasResume && (
            <p style={{ marginTop: 12, color: "var(--muted)" }}>
              <Link href="/resume">Upload resume</Link> required
            </p>
          )}
        </div>
      )}

      {summary && <GenerationSummaryPanel summary={summary} />}

      {step === "interview" && q && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
            <span className="badge badge-info">{String(q.category)}</span>
            <span style={{ color: "var(--muted)" }}>Question {currentIdx + 1} of {questions.length}</span>
          </div>
          <h3 style={{ marginBottom: 16 }}>{String(q.question)}</h3>

          <button className="btn btn-secondary" onClick={() => setShowWhy(!showWhy)} style={{ marginBottom: 16 }}>
            Why was I asked this?
          </button>

          {showWhy && (
            <div className="evidence-box">
              <strong>Why this question?</strong>
              <ul style={{ marginTop: 8, paddingLeft: 20 }}>
                {((q.why_asked as string[]) || []).map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
                {q.focus ? <li>Focus: {String(q.focus)}</li> : null}
                <li>Difficulty: {String(q.difficulty)}</li>
              </ul>
              {evidence && (
                <>
                  <strong style={{ display: "block", marginTop: 12 }}>Resume Evidence</strong>
                  <p style={{ fontSize: 13, marginTop: 4 }}>
                    Source: {String(evidence.source)} → {String(evidence.reference)}
                  </p>
                  {evidence.snippet ? (
                    <p style={{ fontSize: 13, fontStyle: "italic", color: "var(--muted)" }}>
                      &ldquo;{String(evidence.snippet)}&rdquo;
                    </p>
                  ) : null}
                </>
              )}
            </div>
          )}

          {!feedback ? (
            <>
              <div className="form-group" style={{ marginTop: 20 }}>
                <label>Your Answer</label>
                <textarea rows={5} value={answer} onChange={(e) => setAnswer(e.target.value)} />
              </div>
              <button className="btn btn-primary" onClick={submitAnswer} disabled={!answer.trim() || loading}>
                {loading ? "Evaluating..." : "Submit Answer"}
              </button>
            </>
          ) : (
            <div style={{ marginTop: 20 }}>
              <div className="success-msg">Score: {String(feedback.score)}%</div>
              <div className="feedback-section">
                <h4>Strengths</h4>
                <ul>{((feedback.strengths as string[]) || []).map((s, i) => <li key={i}>{s}</li>)}</ul>
              </div>
              <div className="feedback-section">
                <h4>Weaknesses</h4>
                <ul>{((feedback.weaknesses as string[]) || []).map((s, i) => <li key={i}>{s}</li>)}</ul>
              </div>
              <div className="feedback-section">
                <h4>Improvements</h4>
                <ul>{((feedback.improvement_suggestions as string[]) || []).map((s, i) => <li key={i}>{s}</li>)}</ul>
              </div>
              {currentIdx + 1 < questions.length ? (
                <button className="btn btn-primary" onClick={nextQuestion} style={{ marginTop: 16 }}>
                  Next Question →
                </button>
              ) : (
                <button className="btn btn-primary" onClick={() => setStep("done")} style={{ marginTop: 16 }}>
                  Finish Interview
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {step === "done" && (
        <div className="card">
          <h3>Interview Complete</h3>
          <p style={{ marginTop: 12 }}>View your performance on the dashboard.</p>
          <Link href="/dashboard" className="btn btn-primary" style={{ marginTop: 16, display: "inline-block" }}>
            View Dashboard
          </Link>
        </div>
      )}
    </>
  );
}
