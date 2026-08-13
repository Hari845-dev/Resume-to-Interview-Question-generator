"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getUser } from "@/lib/api";

export default function ResumePage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [analysis, setAnalysis] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!getUser()) router.push("/login");
  }, [router]);

  async function handleUpload() {
    if (!file) return;
    setLoading(true);
    setError("");
    try {
      const res = await api.uploadResume(file);
      setResult(res);
      localStorage.setItem("resume_hash", res.resume_hash);
      const a = await api.analyzeResume(res.resume_hash);
      setAnalysis(a);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  const profile = (result?.structured_profile || analysis?.structured_profile) as Record<string, unknown> | undefined;

  return (
    <>
      <h1>Resume Upload & Analysis</h1>
      <p style={{ color: "var(--muted)", marginBottom: 24 }}>
        Upload PDF, DOCX, TXT, or RTF (max 5MB). Resume is hashed and cached per user.
      </p>

      <div className="card">
        <div className="form-group">
          <label>Resume File</label>
          <input
            type="file"
            accept=".pdf,.docx,.txt,.rtf"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
        </div>
        <button className="btn btn-primary" onClick={handleUpload} disabled={!file || loading}>
          {loading ? "Processing..." : "Upload & Parse"}
        </button>
        {error && <div className="error">{error}</div>}
        {result && (
          <div className="success-msg" style={{ marginTop: 16 }}>
            {result.cached ? "Cache hit — reused structured profile" : "Fresh parse — stored in resume cache"}
            {" "}(hash: {(result.resume_hash as string).slice(0, 12)}...)
          </div>
        )}
      </div>

      {profile && (
        <div className="grid-2">
          <div className="card">
            <h3>Skills ({((profile.skills as string[]) || []).length})</h3>
            <div style={{ marginTop: 12 }}>
              {((profile.skills as string[]) || []).map((s) => (
                <span key={s} className="tag">{s}</span>
              ))}
            </div>
          </div>
          <div className="card">
            <h3>Projects ({((profile.projects as Record<string, unknown>[]) || []).length})</h3>
            {((profile.projects as Record<string, unknown>[]) || []).map((p, i) => (
              <div key={i} style={{ marginTop: 12, padding: 12, background: "var(--surface2)", borderRadius: 8 }}>
                <strong>{String(p.title)}</strong>
                <p style={{ fontSize: 13, color: "var(--muted)", marginTop: 4 }}>{String(p.description)}</p>
                {((p.tech_stack as string[]) || []).map((t) => (
                  <span key={t} className="tag">{t}</span>
                ))}
              </div>
            ))}
          </div>
          <div className="card">
            <h3>Experience</h3>
            {((profile.experience as Record<string, unknown>[]) || []).map((e, i) => (
              <div key={i} style={{ marginTop: 8 }}>
                <strong>{String(e.role)}</strong> — {String(e.company)}
              </div>
            ))}
          </div>
          <div className="card">
            <h3>Education & Certifications</h3>
            {((profile.education as Record<string, unknown>[]) || []).map((e, i) => (
              <div key={i}>{String(e.degree)} — {String(e.institution)}</div>
            ))}
            {((profile.certifications as string[]) || []).map((c, i) => (
              <span key={i} className="tag">{c}</span>
            ))}
          </div>
        </div>
      )}
    </>
  );
}
