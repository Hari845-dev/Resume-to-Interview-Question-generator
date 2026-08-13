"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api, getUser } from "@/lib/api";

export default function MatchingPage() {
  const router = useRouter();
  const [match, setMatch] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!getUser()) { router.push("/login"); return; }
    const rh = localStorage.getItem("resume_hash");
    const jh = localStorage.getItem("jd_hash");
    if (!rh || !jh) {
      setError("Upload both resume and JD first.");
      return;
    }
    api.matchSkills(rh, jh).then(setMatch).catch((e) => setError(e.message));
  }, [router]);

  return (
    <>
      <h1>Skill Matching</h1>
      <p style={{ color: "var(--muted)", marginBottom: 24 }}>
        Resume skills ∩ JD skills — structured matching, no repeated Gemini calls.
      </p>

      {error && (
        <div className="error">
          {error}{" "}
          <Link href="/resume">Upload Resume</Link> · <Link href="/jd">Upload JD</Link>
        </div>
      )}

      {match && (
        <div className="grid-3">
          <div className="card">
            <h3 style={{ color: "var(--success)" }}>Matched Skills</h3>
            <div style={{ marginTop: 12 }}>
              {((match.matched_skills as string[]) || []).map((s) => (
                <span key={s} className="tag">{s}</span>
              ))}
              {!((match.matched_skills as string[]) || []).length && (
                <p style={{ color: "var(--muted)" }}>No matches yet</p>
              )}
            </div>
          </div>
          <div className="card">
            <h3 style={{ color: "var(--danger)" }}>Missing Skills</h3>
            <div style={{ marginTop: 12 }}>
              {((match.missing_skills as string[]) || []).map((s) => (
                <span key={s} className="tag">{s}</span>
              ))}
            </div>
          </div>
          <div className="card">
            <h3 style={{ color: "var(--warning)" }}>Weak Areas</h3>
            <div style={{ marginTop: 12 }}>
              {((match.weak_areas as string[]) || []).map((s) => (
                <span key={s} className="tag">{s}</span>
              ))}
            </div>
          </div>
        </div>
      )}

      {match && (
        <div style={{ marginTop: 24 }}>
          <Link href="/interview" className="btn btn-primary">
            Start Job-Specific Interview →
          </Link>
        </div>
      )}
    </>
  );
}
