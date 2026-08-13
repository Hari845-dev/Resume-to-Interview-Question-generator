const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface TokenResponse {
  access_token: string;
  user_id: string;
  email: string;
  name: string;
}

export interface SystemStatus {
  mongodb_connected: boolean;
  gemini_available: boolean;
  resume_cache_active: boolean;
  skill_cache_active: boolean;
  aptitude_bank_count: number;
}

export interface GenerationSummary {
  questions_requested: number;
  cached_questions: number;
  fresh_questions: number;
  cache_hit_rate: number;
  gemini_requests_made: number;
}

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("token");
}

export function setAuth(data: TokenResponse) {
  localStorage.setItem("token", data.access_token);
  localStorage.setItem("user", JSON.stringify(data));
}

export function clearAuth() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
  localStorage.removeItem("resume_hash");
  localStorage.removeItem("jd_hash");
}

export function getUser(): TokenResponse | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem("user");
  return raw ? JSON.parse(raw) : null;
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  auth = true
): Promise<T> {
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string>),
  };
  if (auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = headers["Content-Type"] || "application/json";
  }

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Request failed");
  }
  return res.json();
}

export const api = {
  register: (email: string, password: string, name: string) =>
    request<TokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, name }),
    }, false),

  login: (email: string, password: string) =>
    request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }, false),

  status: () => request<SystemStatus>("/status", {}, false),

  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ resume_hash: string; structured_profile: Record<string, unknown>; cached: boolean }>(
      "/resumes", { method: "POST", body: fd }
    );
  },

  analyzeResume: (hash: string) =>
    request<{ structured_profile: Record<string, unknown>; skills_count: number; projects_count: number }>(
      `/resumes/${hash}`
    ),

  uploadJD: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<{ jd_hash: string; structured_jd: Record<string, unknown>; cached: boolean }>(
      "/jds", { method: "POST", body: fd }
    );
  },

  matchSkills: (resumeHash: string, jdHash: string) =>
    request<{
      matched_skills: string[];
      missing_skills: string[];
      weak_areas: string[];
    }>(`/jds/${resumeHash}/${jdHash}/match`),

  generateInterview: (data: Record<string, unknown>) =>
    request<{ questions: Record<string, unknown>[]; generation_summary: GenerationSummary }>(
      "/interviews/generate", { method: "POST", body: JSON.stringify(data) }
    ),

  generateQuiz: (data: Record<string, unknown>) =>
    request<{ questions: Record<string, unknown>[]; generation_summary: GenerationSummary }>(
      "/quizzes/generate", { method: "POST", body: JSON.stringify(data) }
    ),

  getAptitude: (params: Record<string, string>) => {
    const qs = new URLSearchParams(params).toString();
    return request<{ questions: Record<string, unknown>[]; total: number }>(`/aptitude?${qs}`);
  },

  createSession: (data: Record<string, unknown>) =>
    request<{ session_id: string; questions_served: Record<string, unknown>[] }>(
      "/sessions", { method: "POST", body: JSON.stringify(data) }
    ),

  submitAnswer: (sessionId: string, questionId: string, userAnswer: string) =>
    request<{ feedback: Record<string, unknown>; is_correct?: boolean; session: Record<string, unknown> }>(
      `/sessions/${sessionId}/answer`,
      { method: "POST", body: JSON.stringify({ question_id: questionId, user_answer: userAnswer }) }
    ),

  getSession: (sessionId: string) =>
    request<Record<string, unknown>>(`/sessions/${sessionId}`),

  getDashboard: () => request<Record<string, unknown>>("/dashboard"),
};
