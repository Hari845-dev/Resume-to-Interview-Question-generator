"""API integration tests with mocked MongoDB and Gemini."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.utils.auth import create_access_token


@pytest.fixture
def auth_headers():
    token = create_access_token("user-test-1", "test@example.com", "Test User")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.users = MagicMock()
    db.users.find_one = AsyncMock(return_value=None)
    db.users.insert_one = AsyncMock()
    db.resume_profiles = MagicMock()
    db.resume_profiles.find_one = AsyncMock(return_value=None)
    db.resume_profiles.insert_one = AsyncMock()
    db.resume_profiles.update_one = AsyncMock()
    db.jd_profiles = MagicMock()
    db.jd_profiles.find_one = AsyncMock(return_value=None)
    db.jd_profiles.insert_one = AsyncMock()
    db.skill_question_bank = MagicMock()
    db.skill_question_bank.find_one = AsyncMock(return_value=None)
    db.skill_question_bank.update_one = AsyncMock()
    db.resume_question_bank = MagicMock()
    db.resume_question_bank.find_one = AsyncMock(return_value=None)
    db.resume_question_bank.update_one = AsyncMock()
    db.aptitude_bank = MagicMock()
    db.aptitude_bank.count_documents = AsyncMock(return_value=250)
    db.aptitude_bank.aggregate = MagicMock(return_value=_async_iter([]))
    db.interview_sessions = MagicMock()
    db.interview_sessions.insert_one = AsyncMock()
    db.interview_sessions.find_one = AsyncMock(return_value=None)
    db.interview_sessions.update_one = AsyncMock()
    db.interview_sessions.find = MagicMock(return_value=_async_iter([]))
    db.skill_aliases = MagicMock()
    db.skill_aliases.find_one = AsyncMock(return_value=None)
    db.gemini_key_state = MagicMock()
    db.gemini_key_state.update_one = AsyncMock()
    db.command = AsyncMock()
    return db


async def _async_iter(items):
    for item in items:
        yield item


@pytest.mark.asyncio
async def test_status_endpoint(mock_db):
    with patch("app.services.status_service.ping_db", AsyncMock(return_value=False)):
        with patch("app.services.status_service.AptitudeService.count", AsyncMock(return_value=0)):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                res = await client.get("/status")
    assert res.status_code == 200
    data = res.json()
    assert data["mongodb_connected"] is False
    assert "gemini_available" in data


@pytest.mark.asyncio
async def test_upload_resume_rejects_oversized(auth_headers):
  transport = ASGITransport(app=app)
  big = b"x" * (5 * 1024 * 1024 + 1)
  async with AsyncClient(transport=transport, base_url="http://test") as client:
    res = await client.post(
      "/resumes",
      headers=auth_headers,
      files={"file": ("resume.txt", big, "text/plain")},
    )
  assert res.status_code == 413


@pytest.mark.asyncio
async def test_upload_resume_rejects_unsupported_type(auth_headers):
  transport = ASGITransport(app=app)
  async with AsyncClient(transport=transport, base_url="http://test") as client:
    res = await client.post(
      "/resumes",
      headers=auth_headers,
      files={"file": ("resume.exe", b"data", "application/octet-stream")},
    )
  assert res.status_code == 400


@pytest.mark.asyncio
async def test_protected_route_requires_auth():
  transport = ASGITransport(app=app)
  async with AsyncClient(transport=transport, base_url="http://test") as client:
    res = await client.get("/dashboard")
  assert res.status_code == 401


@pytest.mark.asyncio
async def test_resume_cache_hit(mock_db, auth_headers):
  cached_profile = {
    "_id": "doc1",
    "user_id": "user-test-1",
    "resume_hash": "abc123",
    "structured_profile": {
      "name": "Test",
      "skills": ["python"],
      "projects": [],
      "experience": [],
      "certifications": [],
      "education": [],
    },
    "created_at": "2026-01-01T00:00:00Z",
    "hit_count": 1,
  }
  mock_db.resume_profiles.find_one = AsyncMock(return_value=cached_profile)

  with patch("app.services.resume_service.get_db", return_value=mock_db):
    with patch("app.services.resume_service.validate_upload", AsyncMock(return_value=b"x" * 60)):
      with patch("app.services.resume_service.hash_content", return_value="abc123"):
        with patch(
          "app.services.resume_service.extract_text_from_bytes",
          return_value="a" * 60,
        ):
          transport = ASGITransport(app=app)
          async with AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.post(
              "/resumes",
              headers=auth_headers,
              files={"file": ("resume.txt", b"x" * 60, "text/plain")},
            )
  assert res.status_code == 200
  assert res.json()["cached"] is True


@pytest.mark.asyncio
async def test_gemini_key_rotation_on_429():
  from app.ai.gemini_orchestrator import GeminiOrchestrator

  with patch("app.ai.gemini_orchestrator.get_settings") as mock_settings:
    mock_settings.return_value.gemini_api_keys = ["key1", "key2"]
    mock_settings.return_value.gemini_model = "gemini-2.0-flash"
    orch = GeminiOrchestrator()

    call_count = 0

    def fake_generate(*args, **kwargs):
      nonlocal call_count
      call_count += 1
      if call_count == 1:
        raise Exception("429 quota exceeded")
      mock_resp = MagicMock()
      mock_resp.text = '{"result": "ok"}'
      return mock_resp

    with patch("app.ai.gemini_orchestrator.genai.configure"):
      with patch("app.ai.gemini_orchestrator.genai.GenerativeModel") as mock_model_cls:
        mock_model_cls.return_value.generate_content = fake_generate
        with patch("app.ai.gemini_orchestrator.get_db") as mock_get_db:
          mock_get_db.return_value.gemini_key_state.update_one = AsyncMock()
          parsed, count = await orch.generate_json("test prompt")
    assert parsed == {"result": "ok"}
    assert count == 1
