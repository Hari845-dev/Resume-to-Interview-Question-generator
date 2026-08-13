"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, getUser } from "@/lib/api";

export default function JDPage() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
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
      const res = await api.uploadJD(file);
      setResult(res);
      localStorage.setItem("jd_hash", res.jd_hash);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  const jd = result?.structured_jd as Record<string, unknown> | undefined;

  return (
    <>
      <h1>Job Description Upload & Analysis</h1>
      <p style={{ color: "var(--muted)", marginBottom: 24 }}>
        JD is parsed once, hashed, and cached globally by content.
      </p>

      <div className="card">
        <div className="form-group">
          <label>Job Description File</label>
          <input type="file" accept=".pdf,.docx,.txt,.rtf" onChange={(e) => setFile(e.target.files?.[0] || null)} />
        </div>
        <button className="btn btn-primary" onClick={handleUpload} disabled={!file || loading}>
          {loading ? "Processing..." : "Upload & Parse JD"}
        </button>
        {error && <div className="error">{error}</div>}
        {result && (
          <div className="success-msg" style={{ marginTop: 16 }}>
            {result.cached ? "Cache hit — reused structured JD" : "Fresh parse — stored in JD cache"}
          </div>
        )}
      </div>

      {jd && (
        <div className="grid-2">
          <div className="card">
            <h3>Required Skills</h3>
            <div style={{ marginTop: 12 }}>
              {((jd.required_skills as string[]) || []).map((s) => (
                <span key={s} className="tag">{s}</span>
              ))}
            </div>
          </div>
          <div className="card">
            <h3>Preferred Skills</h3>
            <div style={{ marginTop: 12 }}>
              {((jd.preferred_skills as string[]) || []).map((s) => (
                <span key={s} className="tag">{s}</span>
              ))}
            </div>
          </div>
          <div className="card" style={{ gridColumn: "1 / -1" }}>
            <h3>Responsibilities</h3>
            <ul style={{ marginTop: 12, paddingLeft: 20 }}>
              {((jd.responsibilities as string[]) || []).map((r, i) => (
                <li key={i} style={{ marginBottom: 6 }}>{r}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </>
  );
}
