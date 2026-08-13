from fastapi import HTTPException, UploadFile

from app.ai.gemini_orchestrator import get_gemini_orchestrator
from app.database import get_db
from app.schemas.jd import JDProfileResponse, SkillMatchResponse, StructuredJD
from app.services.resume_service import ResumeService
from app.services.skill_normalization import get_skill_normalization_service
from app.utils.file_parser import extract_text_from_bytes, validate_upload
from app.utils.text import hash_content, utcnow


class JDService:
    async def upload_and_parse(self, user_id: str, file: UploadFile) -> JDProfileResponse:
        content = await validate_upload(file)
        filename = file.filename or "jd.txt"
        raw_text = extract_text_from_bytes(content, filename)
        if len(raw_text.strip()) < 30:
            raise HTTPException(status_code=400, detail="JD text too short or unreadable")

        jd_hash = hash_content(raw_text)
        db = get_db()

        cached = await db.jd_profiles.find_one({"jd_hash": jd_hash})
        if cached:
            return JDProfileResponse(
                jd_hash=jd_hash,
                structured_jd=StructuredJD(**cached["structured_jd"]),
                cached=True,
                created_at=cached.get("created_at"),
            )

        structured = await self._extract_jd(raw_text)
        norm = get_skill_normalization_service()
        structured.required_skills = await norm.normalize_list(structured.required_skills)
        structured.preferred_skills = await norm.normalize_list(structured.preferred_skills)

        doc = {
            "jd_hash": jd_hash,
            "structured_jd": structured.model_dump(),
            "created_at": utcnow(),
        }
        await db.jd_profiles.insert_one(doc)
        return JDProfileResponse(
            jd_hash=jd_hash,
            structured_jd=structured,
            cached=False,
            created_at=doc["created_at"],
        )

    async def match_skills(
        self, user_id: str, resume_hash: str, jd_hash: str
    ) -> SkillMatchResponse:
        db = get_db()
        resume_svc = ResumeService()
        profile = await resume_svc.get_profile(user_id, resume_hash)

        jd_doc = await db.jd_profiles.find_one({"jd_hash": jd_hash})
        if not jd_doc:
            raise HTTPException(status_code=404, detail="JD not found")

        jd = StructuredJD(**jd_doc["structured_jd"])
        resume_skills = set(profile.skills)
        required = set(jd.required_skills)
        preferred = set(jd.preferred_skills)
        all_jd = required | preferred

        matched = sorted(resume_skills & all_jd)
        missing = sorted(required - resume_skills)
        weak = sorted(preferred - resume_skills)

        return SkillMatchResponse(
            resume_hash=resume_hash,
            jd_hash=jd_hash,
            matched_skills=matched,
            missing_skills=missing,
            weak_areas=weak,
            resume_skills=sorted(resume_skills),
            jd_required_skills=sorted(required),
        )

    async def get_structured_jd(self, jd_hash: str) -> StructuredJD:
        db = get_db()
        doc = await db.jd_profiles.find_one({"jd_hash": jd_hash})
        if not doc:
            raise HTTPException(status_code=404, detail="JD not found")
        return StructuredJD(**doc["structured_jd"])

    async def _extract_jd(self, text: str) -> StructuredJD:
        gemini = get_gemini_orchestrator()
        if not gemini.is_available:
            return self._fallback_jd(text)

        prompt = """Extract structured job description from the text.
Return JSON:
{
  "required_skills": ["skill1"],
  "preferred_skills": ["skill2"],
  "responsibilities": ["responsibility1"]
}
Do not invent requirements not present in the JD."""

        parsed, _ = await gemini.generate_json(prompt, {"jd_text": text[:12000]})
        if isinstance(parsed, dict):
            return StructuredJD.model_validate(parsed)
        raise HTTPException(status_code=502, detail="Invalid JD extraction response")

    def _fallback_jd(self, text: str) -> StructuredJD:
        common = ["python", "sql", "javascript", "react", "aws", "docker"]
        lower = text.lower()
        found = [s for s in common if s in lower]
        return StructuredJD(required_skills=found[:5], preferred_skills=found[5:8])
