from fastapi import HTTPException, UploadFile

from app.ai.gemini_orchestrator import get_gemini_orchestrator
from app.database import get_db
from app.schemas.resume import ResumeAnalysisResponse, ResumeProfileResponse, StructuredProfile
from app.services.skill_normalization import get_skill_normalization_service
from app.utils.file_parser import extract_text_from_bytes, validate_upload
from app.utils.text import hash_content, utcnow


class ResumeService:
    async def upload_and_parse(self, user_id: str, file: UploadFile) -> ResumeProfileResponse:
        content = await validate_upload(file)
        filename = file.filename or "resume.txt"
        raw_text = extract_text_from_bytes(content, filename)
        if len(raw_text.strip()) < 50:
            raise HTTPException(status_code=400, detail="Resume text too short or unreadable")

        resume_hash = hash_content(raw_text)
        db = get_db()

        cached = await db.resume_profiles.find_one({"user_id": user_id, "resume_hash": resume_hash})
        if cached:
            await db.resume_profiles.update_one(
                {"_id": cached["_id"]},
                {"$set": {"last_used_at": utcnow()}, "$inc": {"hit_count": 1}},
            )
            profile = StructuredProfile(**cached["structured_profile"])
            return ResumeProfileResponse(
                resume_hash=resume_hash,
                structured_profile=profile,
                cached=True,
                created_at=cached.get("created_at"),
            )

        structured = await self._extract_profile(raw_text)
        norm = get_skill_normalization_service()
        structured.skills = await norm.normalize_list(structured.skills)
        for project in structured.projects:
            project.tech_stack = await norm.normalize_list(project.tech_stack)

        doc = {
            "user_id": user_id,
            "resume_hash": resume_hash,
            "structured_profile": structured.model_dump(),
            "created_at": utcnow(),
            "last_used_at": utcnow(),
            "hit_count": 0,
        }
        await db.resume_profiles.insert_one(doc)
        return ResumeProfileResponse(
            resume_hash=resume_hash,
            structured_profile=structured,
            cached=False,
            created_at=doc["created_at"],
        )

    async def get_analysis(self, user_id: str, resume_hash: str) -> ResumeAnalysisResponse:
        db = get_db()
        doc = await db.resume_profiles.find_one({"user_id": user_id, "resume_hash": resume_hash})
        if not doc:
            raise HTTPException(status_code=404, detail="Resume not found")
        profile = StructuredProfile(**doc["structured_profile"])
        return ResumeAnalysisResponse(
            resume_hash=resume_hash,
            structured_profile=profile,
            skills_count=len(profile.skills),
            projects_count=len(profile.projects),
            experience_count=len(profile.experience),
        )

    async def get_profile(self, user_id: str, resume_hash: str) -> StructuredProfile:
        db = get_db()
        doc = await db.resume_profiles.find_one({"user_id": user_id, "resume_hash": resume_hash})
        if not doc:
            raise HTTPException(status_code=404, detail="Resume not found")
        return StructuredProfile(**doc["structured_profile"])

    async def _extract_profile(self, text: str) -> StructuredProfile:
        gemini = get_gemini_orchestrator()
        if not gemini.is_available:
            return self._fallback_profile(text)

        prompt = """Extract a structured candidate profile from the resume text.
Return JSON:
{
  "name": "string or null",
  "skills": ["skill1"],
  "projects": [{"title": "...", "description": "...", "tech_stack": ["..."]}],
  "experience": [{"role": "...", "company": "...", "duration_months": 0, "responsibilities": ["..."]}],
  "certifications": ["..."],
  "education": [{"degree": "...", "institution": "...", "year": 0}]
}
Do not invent information not present in the resume."""

        try:
            parsed, _ = await gemini.generate_json(prompt, {"resume_text": text[:12000]})
            if isinstance(parsed, dict):
                return StructuredProfile.model_validate(parsed)
            raise HTTPException(status_code=502, detail="Invalid resume extraction response")
        except HTTPException:
            return self._fallback_profile(text)

    def _fallback_profile(self, text: str) -> StructuredProfile:
        """Minimal extraction when Gemini is unavailable."""
        import re

        skills = []
        common = [
            "python", "java", "javascript", "react", "node", "sql", "mongodb",
            "aws", "docker", "kubernetes", "flask", "fastapi", "machine learning",
        ]
        lower = text.lower()
        for s in common:
            if s in lower:
                skills.append(s)
        return StructuredProfile(skills=skills)
