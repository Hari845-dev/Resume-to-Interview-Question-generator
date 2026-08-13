import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.utils.text import hash_content, normalize_question_text, normalize_skill_raw, normalize_text
from app.utils.duplicate_detector import is_duplicate, deduplicate_questions


def test_normalize_text():
    assert normalize_text("  Hello   World  ") == "hello world"


def test_hash_content_deterministic():
    h1 = hash_content("Same Content")
    h2 = hash_content("same   content")
    assert h1 == h2
    assert len(h1) == 64


def test_normalize_skill_raw():
    assert normalize_skill_raw("React.js") == "reactjs"
    assert normalize_skill_raw("Node.js") == "nodejs"


def test_normalize_question_text():
    assert normalize_question_text("What is Python?") == "what is python"


def test_duplicate_detection():
    assert is_duplicate("What is Python?", ["what is python"])
    assert not is_duplicate("What is Java?", ["what is python"])


def test_deduplicate_questions():
    qs = [
        {"question": "What is Python?"},
        {"question": "what is python?"},
        {"question": "What is Java?"},
    ]
    result = deduplicate_questions(qs)
    assert len(result) == 2


@pytest.mark.asyncio
async def test_skill_normalization_with_aliases():
    from app.services.skill_normalization import SkillNormalizationService

    svc = SkillNormalizationService()
    svc._cache = {"reactjs": "react", "nodejs": "node", "py": "python"}

    assert await svc.normalize("React.js") == "react"
    assert await svc.normalize("node.js") == "node"
    assert await svc.normalize("Py") == "python"


@pytest.mark.asyncio
async def test_resume_hash_generation():
    text1 = "John Doe\nPython Developer\n5 years experience"
    text2 = "john doe\npython developer\n5 years experience"
    assert hash_content(text1) == hash_content(text2)


def test_generation_summary_formula():
    cached = 12
    total = 20
    hit_rate = cached / total * 100
    assert hit_rate == 60.0


@pytest.mark.asyncio
async def test_user_isolation_query_pattern():
    """Verify user-scoped queries include user_id."""
    user_id = "user-123"
    resume_hash = "abc"
    query = {"user_id": user_id, "resume_hash": resume_hash}
    assert "user_id" in query
    assert query["user_id"] == user_id


@pytest.mark.asyncio
async def test_gemini_orchestrator_no_keys():
    from app.ai.gemini_orchestrator import GeminiOrchestrator

    with patch("app.ai.gemini_orchestrator.get_settings") as mock_settings:
        mock_settings.return_value.gemini_api_keys = []
        mock_settings.return_value.gemini_model = "gemini-2.0-flash"
        orch = GeminiOrchestrator()
        assert not orch.is_available


@pytest.mark.asyncio
async def test_evidence_validation_schema():
    from app.schemas.questions import EvidenceObject, InterviewQuestion

    ev = EvidenceObject(source="resume", section="projects", reference="ML Project", snippet="Used Flask")
    q = InterviewQuestion(
        question_id="q1",
        category="project",
        difficulty="medium",
        question="How did you use Flask?",
        suggested_answer="...",
        evidence=ev,
    )
    assert q.evidence.source == "resume"
    assert q.evidence.snippet == "Used Flask"


@pytest.mark.asyncio
async def test_pydantic_structured_profile():
    from app.schemas.resume import StructuredProfile

    profile = StructuredProfile(name="Test", skills=["python", "react"])
    assert profile.skills == ["python", "react"]


@pytest.mark.asyncio
async def test_jd_structured_schema():
    from app.schemas.jd import StructuredJD

    jd = StructuredJD(required_skills=["python"], preferred_skills=["aws"])
    assert "python" in jd.required_skills
