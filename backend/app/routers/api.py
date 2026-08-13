from fastapi import APIRouter, Depends, File, UploadFile

from app.schemas.common import SystemStatusResponse
from app.schemas.jd import JDProfileResponse, SkillMatchResponse
from app.schemas.questions import (
    AptitudeResponse,
    GenerateInterviewRequest,
    GenerateInterviewResponse,
    GenerateQuizRequest,
    GenerateQuizResponse,
)
from app.schemas.resume import ResumeAnalysisResponse, ResumeProfileResponse
from app.schemas.sessions import (
    CreateSessionRequest,
    DashboardMetrics,
    SessionResponse,
    SessionStatsResponse,
    SubmitAnswerRequest,
    SubmitAnswerResponse,
)
from app.services.aptitude_service import AptitudeService
from app.services.jd_service import JDService
from app.services.question_service import QuestionGenerationService
from app.services.resume_service import ResumeService
from app.services.session_service import SessionService
from app.services.status_service import StatusService
from app.utils.auth import get_current_user_id

router = APIRouter(tags=["api"])


@router.get("/status", response_model=SystemStatusResponse)
async def system_status():
    return await StatusService().get_status()


@router.post("/resumes", response_model=ResumeProfileResponse)
async def upload_resume(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    return await ResumeService().upload_and_parse(user_id, file)


@router.get("/resumes/{resume_hash}", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    resume_hash: str,
    user_id: str = Depends(get_current_user_id),
):
    return await ResumeService().get_analysis(user_id, resume_hash)


@router.post("/jds", response_model=JDProfileResponse)
async def upload_jd(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    return await JDService().upload_and_parse(user_id, file)


@router.get("/jds/{resume_hash}/{jd_hash}/match", response_model=SkillMatchResponse)
async def match_skills(
    resume_hash: str,
    jd_hash: str,
    user_id: str = Depends(get_current_user_id),
):
    return await JDService().match_skills(user_id, resume_hash, jd_hash)


@router.post("/interviews/generate", response_model=GenerateInterviewResponse)
async def generate_interview(
    req: GenerateInterviewRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await QuestionGenerationService().generate_interview(user_id, req)


@router.post("/quizzes/generate", response_model=GenerateQuizResponse)
async def generate_quiz(
    req: GenerateQuizRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await QuestionGenerationService().generate_quiz(user_id, req)


@router.get("/aptitude", response_model=AptitudeResponse)
async def get_aptitude(
    category: str | None = None,
    difficulty: str | None = None,
    limit: int = 10,
    user_id: str = Depends(get_current_user_id),
):
    return await AptitudeService().get_questions(category, difficulty, limit)


@router.post("/sessions", response_model=SessionResponse)
async def create_session(
    req: CreateSessionRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await SessionService().create_session(user_id, req)


@router.post("/sessions/{session_id}/answer", response_model=SubmitAnswerResponse)
async def submit_answer(
    session_id: str,
    req: SubmitAnswerRequest,
    user_id: str = Depends(get_current_user_id),
):
    return await SessionService().submit_answer(user_id, session_id, req)


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    return await SessionService().get_session(user_id, session_id)


@router.get("/sessions/{session_id}/stats", response_model=SessionStatsResponse)
async def get_session_stats(
    session_id: str,
    user_id: str = Depends(get_current_user_id),
):
    return await SessionService().get_session_stats(user_id, session_id)


@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard(user_id: str = Depends(get_current_user_id)):
    return await SessionService().get_dashboard(user_id)
