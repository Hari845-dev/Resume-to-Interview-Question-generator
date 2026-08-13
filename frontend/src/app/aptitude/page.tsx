"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, getUser } from "@/lib/api";

export default function AptitudePage() {
  const router = useRouter();
  const [questions, setQuestions] = useState<Record<string, unknown>[]>([]);
  const [sessionId, setSessionId] = useState("");
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selected, setSelected] = useState("");
  const [score, setScore] = useState(0);
  const [feedback, setFeedback] = useState<boolean | null>(null);
  const [done, setDone] = useState(false);
  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!getUser()) router.push("/login");
  }, [router]);

  async function startTest() {
    setLoading(true);
    setError("");
    try {
      const params: Record<string, string> = { limit: "10" };
      if (category) params.category = category;
      if (difficulty) params.difficulty = difficulty;
      const res = await api.getAptitude(params);
      const qs = res.questions.map((q) => ({
        ...q,
        question_id: q.question_id,
        category: "aptitude",
        source: "cache",
        suggested_answer: q.explanation,
        evidence: { source: "skill_bank", reference: "aptitude_bank" },
      }));
      setQuestions(qs);
      const rh = localStorage.getItem("resume_hash") || "aptitude-only";
      const session = await api.createSession({
        resume_hash: rh,
        mode: "aptitude",
        questions: qs,
      });
      setSessionId(session.session_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load aptitude questions");
    } finally {
      setLoading(false);
    }
  }

  async function submit() {
    if (!sessionId || !questions[currentIdx]) return;
    setLoading(true);
    try {
      const q = questions[currentIdx];
      const res = await api.submitAnswer(sessionId, String(q.question_id), selected);
      const correct = !!res.is_correct;
      setFeedback(correct);
      if (correct) setScore((s) => s + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submit failed");
    } finally {
      setLoading(false);
    }
  }

  const q = questions[currentIdx];

  return (
    <>
      <h1>Aptitude Test</h1>
      <p style={{ color: "var(--muted)", marginBottom: 24 }}>
        Fully static aptitude bank — zero Gemini calls at request time.
      </p>

      {error && <div className="error">{error}</div>}

      {!questions.length && (
        <div className="card">
          <div className="grid-2">
            <div className="form-group">
              <label>Category</label>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="">All</option>
                <option value="quantitative">Quantitative</option>
                <option value="verbal">Verbal</option>
                <option value="logical">Logical</option>
              </select>
            </div>
            <div className="form-group">
              <label>Difficulty</label>
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="">All</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>
          <button className="btn btn-primary" onClick={startTest} disabled={loading}>
            {loading ? "Loading..." : "Start Aptitude Test"}
          </button>
        </div>
      )}

      {q && !done && (
        <div className="card">
          <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
            <span className="badge badge-info">{String(q.category)}</span>
            <span className="badge badge-warning">{String(q.difficulty)}</span>
            <span style={{ color: "var(--muted)", marginLeft: "auto" }}>
              {currentIdx + 1} / {questions.length}
            </span>
          </div>
          <h3>{String(q.question)}</h3>
          {feedback === null ? (
            <>
              {((q.options as string[]) || []).map((opt) => (
                <label key={opt} style={{ display: "block", marginBottom: 8, cursor: "pointer" }}>
                  <input
                    type="radio"
                    name="apt"
                    value={opt}
                    checked={selected === opt}
                    onChange={() => setSelected(opt)}
                    style={{ width: "auto", marginRight: 8 }}
                  />
                  {opt}
                </label>
              ))}
              <button className="btn btn-primary" onClick={submit} disabled={!selected || loading} style={{ marginTop: 16 }}>
                Submit
              </button>
            </>
          ) : (
            <div>
              <div className={feedback ? "success-msg" : "error"}>
                {feedback ? "Correct!" : "Incorrect"}
              </div>
              {q.explanation ? (
                <p style={{ marginTop: 8, color: "var(--muted)" }}>{String(q.explanation)}</p>
              ) : null}
              {currentIdx + 1 < questions.length ? (
                <button
                  className="btn btn-primary"
                  onClick={() => { setFeedback(null); setSelected(""); setCurrentIdx((i) => i + 1); }}
                  style={{ marginTop: 16 }}
                >
                  Next →
                </button>
              ) : (
                <button className="btn btn-primary" onClick={() => setDone(true)} style={{ marginTop: 16 }}>
                  See Results
                </button>
              )}
            </div>
          )}
        </div>
      )}

      {done && (
        <div className="card">
          <h3>Aptitude Test Complete</h3>
          <p style={{ fontSize: 24, marginTop: 12 }}>
            Score: {score}/{questions.length} ({Math.round(score / questions.length * 100)}%)
          </p>
          <Link href="/dashboard" className="btn btn-primary" style={{ marginTop: 16, display: "inline-block" }}>
            Dashboard
          </Link>
        </div>
      )}
    </>
  );
}
