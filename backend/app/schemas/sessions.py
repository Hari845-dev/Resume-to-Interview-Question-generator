from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import GenerationSummary, SessionMode, SessionStatus
from app.schemas.questions import InterviewQuestion


class AnswerFeedback(BaseModel):
    score: float = Field(ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    missing_points: list[str] = Field(default_factory=list)
    improvement_suggestions: list[str] = Field(default_factory=list)
    ideal_answer: str = ""


class SessionAnswer(BaseModel):
    question_id: str
    user_answer: str
    submitted_at: datetime
    ai_feedback: AnswerFeedback | None = None
    score: float | None = None
    is_correct: bool | None = None


class QuestionServed(BaseModel):
    question_id: str
    question: str
    category: str
    source: str
    difficulty: str = "medium"
    skill_tag: str | None = None
    evidence: dict | None = None
    options: list[str] | None = None
    correct_answer: str | None = None
    why_asked: list[str] = Field(default_factory=list)
    focus: str | None = None
    suggested_answer: str = ""


class CreateSessionRequest(BaseModel):
    resume_hash: str
    jd_hash: str | None = None
    mode: SessionMode = "job_specific"
    questions: list[InterviewQuestion] | None = None
    generation_summary: GenerationSummary | None = None


class SubmitAnswerRequest(BaseModel):
    question_id: str
    user_answer: str


class SessionResponse(BaseModel):
    session_id: str
    user_id: str
    resume_hash: str
    jd_hash: str | None
    mode: SessionMode
    status: SessionStatus
    current_question_index: int
    questions_served: list[QuestionServed]
    answers: list[SessionAnswer]
    overall_score: float | None
    started_at: datetime
    completed_at: datetime | None = None


class SubmitAnswerResponse(BaseModel):
    feedback: AnswerFeedback | None = None
    is_correct: bool | None = None
    session: SessionResponse


class SessionStatsResponse(BaseModel):
    session_id: str
    questions_attempted: int
    questions_completed: int
    average_score: float
    technical_score: float
    hr_score: float
    aptitude_score: float
    quiz_score: float
    accuracy: float
    strong_skills: list[str]
    weak_skills: list[str]
    cache_hit_rate: float
    cached_questions: int
    fresh_questions: int
    gemini_requests: int
    generation_summary: GenerationSummary | None = None


class DashboardMetrics(BaseModel):
    total_sessions: int
    questions_attempted: int
    questions_completed: int
    average_score: float
    technical_score: float
    hr_score: float
    aptitude_score: float
    quiz_score: float
    accuracy: float
    strong_skills: list[str]
    weak_skills: list[str]
    cache_hit_rate: float
    cached_questions: int
    fresh_questions: int
    gemini_requests: int
    session_history: list[dict]
