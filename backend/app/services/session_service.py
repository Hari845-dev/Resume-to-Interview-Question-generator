from fastapi import HTTPException

from app.ai.gemini_orchestrator import get_gemini_orchestrator
from app.database import get_db
from app.schemas.common import GenerationSummary
from app.schemas.questions import InterviewQuestion
from app.schemas.sessions import (
    AnswerFeedback,
    CreateSessionRequest,
    DashboardMetrics,
    QuestionServed,
    SessionAnswer,
    SessionResponse,
    SessionStatsResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)
from app.utils.text import generate_id, utcnow


class SessionService:
    async def create_session(self, user_id: str, req: CreateSessionRequest) -> SessionResponse:
        db = get_db()
        questions_served: list[QuestionServed] = []
        if req.questions:
            for q in req.questions:
                questions_served.append(
                    QuestionServed(
                        question_id=q.question_id,
                        question=q.question,
                        category=q.category,
                        source=q.source,
                        difficulty=q.difficulty,
                        skill_tag=q.skill_tag,
                        evidence=q.evidence.model_dump() if q.evidence else None,
                        options=q.options,
                        correct_answer=q.correct_answer,
                        why_asked=q.why_asked,
                        focus=q.focus,
                        suggested_answer=q.suggested_answer,
                    )
                )

        session_id = generate_id()
        cached_count = sum(1 for q in questions_served if q.source == "cache")
        fresh_count = sum(1 for q in questions_served if q.source not in ("cache",))
        if req.generation_summary:
            cached_count = req.generation_summary.cached_questions
            fresh_count = req.generation_summary.fresh_questions
            gen_gemini = req.generation_summary.gemini_requests_made
        else:
            gen_gemini = 0

        doc = {
            "_id": session_id,
            "user_id": user_id,
            "resume_hash": req.resume_hash,
            "jd_hash": req.jd_hash,
            "mode": req.mode,
            "status": "in_progress",
            "current_question_index": 0,
            "questions_served": [q.model_dump() for q in questions_served],
            "answers": [],
            "overall_score": None,
            "started_at": utcnow(),
            "completed_at": None,
            "metrics": {
                "cached_questions": cached_count,
                "fresh_questions": fresh_count,
                "gemini_requests": gen_gemini,
            },
        }
        await db.interview_sessions.insert_one(doc)
        return self._to_response(doc)

    async def get_session(self, user_id: str, session_id: str) -> SessionResponse:
        doc = await self._get_user_session(user_id, session_id)
        return self._to_response(doc)

    async def submit_answer(
        self, user_id: str, session_id: str, req: SubmitAnswerRequest
    ) -> SubmitAnswerResponse:
        doc = await self._get_user_session(user_id, session_id)
        if doc["status"] == "completed":
            raise HTTPException(status_code=400, detail="Session already completed")

        question = next(
            (q for q in doc["questions_served"] if q["question_id"] == req.question_id),
            None,
        )
        if not question:
            raise HTTPException(status_code=404, detail="Question not found in session")

        feedback = None
        is_correct = None
        score = None

        if doc["mode"] == "quiz" or doc["mode"] == "aptitude":
            correct_answer = question.get("correct_answer")
            if not correct_answer and doc["mode"] == "aptitude":
                correct_answer = await self._lookup_aptitude_answer(question.get("question_id"))
            is_correct = req.user_answer.strip().lower() == (
                (correct_answer or "").strip().lower()
            )
            score = 100.0 if is_correct else 0.0
            feedback = AnswerFeedback(
                score=score,
                strengths=["Correct answer"] if is_correct else [],
                weaknesses=[] if is_correct else ["Incorrect answer"],
                missing_points=[],
                improvement_suggestions=[question.get("suggested_answer", "")],
                ideal_answer=question.get("correct_answer") or question.get("suggested_answer", ""),
            )
        else:
            feedback, gemini_count = await self._evaluate_answer(question, req.user_answer)
            score = feedback.score
            db = get_db()
            await db.interview_sessions.update_one(
                {"_id": session_id},
                {"$inc": {"metrics.gemini_requests": gemini_count}},
            )

        answer = SessionAnswer(
            question_id=req.question_id,
            user_answer=req.user_answer,
            submitted_at=utcnow(),
            ai_feedback=feedback,
            score=score,
            is_correct=is_correct,
        )

        db = get_db()
        new_index = doc["current_question_index"] + 1
        total_q = len(doc["questions_served"])
        status = "completed" if new_index >= total_q else "in_progress"
        update: dict = {
            "$push": {"answers": answer.model_dump()},
            "$set": {"current_question_index": new_index, "status": status},
        }
        if status == "completed":
            scores = [a.get("score") or (a.get("ai_feedback") or {}).get("score", 0) for a in doc["answers"]]
            scores.append(score or 0)
            avg = sum(scores) / len(scores) if scores else 0
            update["$set"]["overall_score"] = round(avg, 1)
            update["$set"]["completed_at"] = utcnow()

        await db.interview_sessions.update_one({"_id": session_id, "user_id": user_id}, update)
        updated = await self._get_user_session(user_id, session_id)
        return SubmitAnswerResponse(feedback=feedback, is_correct=is_correct, session=self._to_response(updated))

    async def get_session_stats(self, user_id: str, session_id: str) -> SessionStatsResponse:
        doc = await self._get_user_session(user_id, session_id)
        return self._compute_stats(doc)

    async def get_dashboard(self, user_id: str) -> DashboardMetrics:
        db = get_db()
        cursor = db.interview_sessions.find({"user_id": user_id}).sort("started_at", -1)
        sessions = [s async for s in cursor]

        if not sessions:
            return DashboardMetrics(
                total_sessions=0,
                questions_attempted=0,
                questions_completed=0,
                average_score=0,
                technical_score=0,
                hr_score=0,
                aptitude_score=0,
                quiz_score=0,
                accuracy=0,
                strong_skills=[],
                weak_skills=[],
                cache_hit_rate=0,
                cached_questions=0,
                fresh_questions=0,
                gemini_requests=0,
                session_history=[],
            )

        total_attempted = 0
        total_completed = 0
        all_scores: list[float] = []
        tech_scores: list[float] = []
        hr_scores: list[float] = []
        apt_scores: list[float] = []
        quiz_scores: list[float] = []
        cached_total = 0
        fresh_total = 0
        gemini_total = 0
        skill_scores: dict[str, list[float]] = {}
        history = []

        for s in sessions:
            stats = self._compute_stats(s)
            total_attempted += stats.questions_attempted
            total_completed += stats.questions_completed
            if stats.average_score:
                all_scores.append(stats.average_score)
            cached_total += stats.cached_questions
            fresh_total += stats.fresh_questions
            gemini_total += stats.gemini_requests

            if s["mode"] == "aptitude":
                apt_scores.append(stats.average_score)
            elif s["mode"] == "quiz":
                quiz_scores.append(stats.average_score)
            else:
                for a in s.get("answers", []):
                    q = next(
                        (q for q in s["questions_served"] if q["question_id"] == a["question_id"]),
                        None,
                    )
                    if q:
                        cat = q.get("category", "")
                        sc = (a.get("ai_feedback") or {}).get("score", a.get("score", 0))
                        if cat in ("technical", "problem_solving", "jd_matched"):
                            tech_scores.append(sc)
                        elif cat == "hr":
                            hr_scores.append(sc)
                        skill = q.get("skill_tag")
                        if skill:
                            skill_scores.setdefault(skill, []).append(sc)

            history.append(
                {
                    "session_id": s["_id"],
                    "mode": s["mode"],
                    "status": s["status"],
                    "overall_score": s.get("overall_score"),
                    "started_at": s["started_at"].isoformat() if s.get("started_at") else None,
                }
            )

        def avg(lst: list[float]) -> float:
            return round(sum(lst) / len(lst), 1) if lst else 0.0

        strong = sorted(skill_scores, key=lambda k: avg(skill_scores[k]), reverse=True)[:5]
        weak = sorted(skill_scores, key=lambda k: avg(skill_scores[k]))[:5]

        total_q = cached_total + fresh_total
        hit_rate = (cached_total / total_q * 100) if total_q else 0

        return DashboardMetrics(
            total_sessions=len(sessions),
            questions_attempted=total_attempted,
            questions_completed=total_completed,
            average_score=avg(all_scores),
            technical_score=avg(tech_scores),
            hr_score=avg(hr_scores),
            aptitude_score=avg(apt_scores),
            quiz_score=avg(quiz_scores),
            accuracy=avg(all_scores),
            strong_skills=strong,
            weak_skills=weak,
            cache_hit_rate=round(hit_rate, 1),
            cached_questions=cached_total,
            fresh_questions=fresh_total,
            gemini_requests=gemini_total,
            session_history=history,
        )

    async def _lookup_aptitude_answer(self, question_id: str | None) -> str | None:
        if not question_id:
            return None
        from bson import ObjectId
        from bson.errors import InvalidId

        db = get_db()
        try:
            doc = await db.aptitude_bank.find_one({"_id": ObjectId(question_id)})
        except InvalidId:
            doc = await db.aptitude_bank.find_one({"question": question_id})
        if doc:
            return doc.get("correct_answer")
        return None

    async def _evaluate_answer(self, question: dict, user_answer: str) -> tuple[AnswerFeedback, int]:
        gemini = get_gemini_orchestrator()
        if not gemini.is_available:
            return AnswerFeedback(
                score=50.0,
                strengths=["Answer submitted"],
                weaknesses=["AI evaluation unavailable without Gemini keys"],
                missing_points=[],
                improvement_suggestions=["Configure Gemini API keys for detailed feedback"],
                ideal_answer=question.get("suggested_answer", ""),
            ), 0

        prompt = """Evaluate the candidate's interview answer.
Return JSON:
{
  "score": 0-100,
  "strengths": ["..."],
  "weaknesses": ["..."],
  "missing_points": ["..."],
  "improvement_suggestions": ["..."],
  "ideal_answer": "..."
}
Do not invent candidate facts. Base evaluation on the question and answer only."""

        context = {
            "question": question.get("question"),
            "suggested_answer": question.get("suggested_answer"),
            "user_answer": user_answer,
            "evidence": question.get("evidence"),
        }
        parsed, count = await gemini.generate_json(prompt, context)
        return AnswerFeedback.model_validate(parsed), count

    async def _get_user_session(self, user_id: str, session_id: str) -> dict:
        db = get_db()
        doc = await db.interview_sessions.find_one({"_id": session_id, "user_id": user_id})
        if not doc:
            raise HTTPException(status_code=404, detail="Session not found")
        return doc

    def _to_response(self, doc: dict) -> SessionResponse:
        return SessionResponse(
            session_id=doc["_id"],
            user_id=doc["user_id"],
            resume_hash=doc["resume_hash"],
            jd_hash=doc.get("jd_hash"),
            mode=doc["mode"],
            status=doc["status"],
            current_question_index=doc["current_question_index"],
            questions_served=[QuestionServed(**q) for q in doc["questions_served"]],
            answers=[SessionAnswer(**a) for a in doc.get("answers", [])],
            overall_score=doc.get("overall_score"),
            started_at=doc["started_at"],
            completed_at=doc.get("completed_at"),
        )

    def _compute_stats(self, doc: dict) -> SessionStatsResponse:
        answers = doc.get("answers", [])
        scores = [(a.get("ai_feedback") or {}).get("score", a.get("score", 0)) for a in answers]
        avg = round(sum(scores) / len(scores), 1) if scores else 0

        tech, hr, apt, quiz = [], [], [], []
        for a in answers:
            q = next(
                (q for q in doc["questions_served"] if q["question_id"] == a["question_id"]),
                None,
            )
            sc = (a.get("ai_feedback") or {}).get("score", a.get("score", 0))
            if not q:
                continue
            if doc["mode"] == "aptitude":
                apt.append(sc)
            elif doc["mode"] == "quiz":
                quiz.append(sc)
            elif q.get("category") == "hr":
                hr.append(sc)
            else:
                tech.append(sc)

        def a(lst): return round(sum(lst) / len(lst), 1) if lst else 0.0

        metrics = doc.get("metrics", {})
        cached = metrics.get("cached_questions", 0)
        fresh = metrics.get("fresh_questions", 0)
        total = cached + fresh
        hit_rate = (cached / total * 100) if total else 0

        return SessionStatsResponse(
            session_id=doc["_id"],
            questions_attempted=len(answers),
            questions_completed=len(answers),
            average_score=avg,
            technical_score=a(tech),
            hr_score=a(hr),
            aptitude_score=a(apt),
            quiz_score=a(quiz),
            accuracy=avg,
            strong_skills=[],
            weak_skills=[],
            cache_hit_rate=round(hit_rate, 1),
            cached_questions=cached,
            fresh_questions=fresh,
            gemini_requests=metrics.get("gemini_requests", 0),
            generation_summary=GenerationSummary(
                questions_requested=len(doc["questions_served"]),
                cached_questions=cached,
                fresh_questions=fresh,
                cache_hit_rate=round(hit_rate, 1),
                gemini_requests_made=metrics.get("gemini_requests", 0),
            ) if total else None,
        )
