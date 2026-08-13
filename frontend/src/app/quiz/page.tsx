"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, GenerationSummary, getUser } from "@/lib/api";
import GenerationSummaryPanel from "@/components/GenerationSummaryPanel";

export default function QuizPage() {
  const router = useRouter();
  const [questions, setQuestions] = useState<Record<string, unknown>[]>([]);
  const [summary, setSummary] = useState<GenerationSummary | null>(null);
  const [sessionId, setSessionId] = useState("");
  const [currentIdx, setCurrentIdx] = useState(0);
  const [selected, setSelected] = useState("");
  const [feedback, setFeedback] = useState<Record<string, unknown> | null>(null);
  const [score, setScore] = useState(0);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!getUser()) router.push("/login");
  }, [router]);

  async function startQuiz() {
    const rh = localStorage.getItem("resume_hash");
    if (!rh) { setError("Upload a resume first."); return; }
    setLoading(true);
    try {
      const res = await api.generateQuiz({ resume_hash: rh, total_questions: 5 });
      setQuestions(res.questions);
      setSummary(res.generation_summary);
      const session = await api.createSession({
        resume_hash: rh,
        mode: "quiz",
        questions: res.questions,
        generation_summary: res.generation_summary,
      });
      setSessionId(session.session_id);
      setCurrentIdx(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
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
      setFeedback(res.feedback);
      if (res.is_correct) setScore((s) => s + 1);
      if (currentIdx + 1 >= questions.length) setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Submit failed");
    } finally {
      setLoading(false);
    }
  }

  const q = questions[currentIdx];

  return (
    <>
      <h1>Technical Quiz</h1>
      <p style={{ color: "var(--muted)", marginBottom: 24 }}>
        MCQ questions from global skill_question_bank — cached and reused across users.
      </p>

      {error && <div className="error">{error}</div>}

      {!questions.length && (
        <button className="btn btn-primary" onClick={startQuiz} disabled={loading}>
          {loading ? "Loading..." : "Start Quiz"}
        </button>
      )}

      {summary && <GenerationSummaryPanel summary={summary} />}

      {q && !done && (
        <div className="card">
          <span style={{ color: "var(--muted)" }}>Question {currentIdx + 1} of {questions.length}</span>
          <h3 style={{ margin: "16px 0" }}>{String(q.question)}</h3>
          {!feedback ? (
            <>
              {((q.options as string[]) || []).map((opt) => (
                <label key={opt} style={{ display: "block", marginBottom: 8, cursor: "pointer" }}>
                  <input
                    type="radio"
                    name="quiz"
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
              <div className={feedback.score === 100 ? "success-msg" : "error"}>
                {feedback.score === 100 ? "Correct!" : "Incorrect"}
              </div>
              <p style={{ marginTop: 8 }}>{String(feedback.ideal_answer)}</p>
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
          <h3>Quiz Complete</h3>
          <p style={{ fontSize: 24, marginTop: 12 }}>Score: {score}/{questions.length}</p>
          <Link href="/dashboard" className="btn btn-primary" style={{ marginTop: 16, display: "inline-block" }}>
            Dashboard
          </Link>
        </div>
      )}
    </>
  );
}
