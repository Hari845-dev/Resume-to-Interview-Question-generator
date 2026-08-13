import hashlib
import re
import uuid
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_id() -> str:
    return str(uuid.uuid4())


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def hash_content(text: str) -> str:
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def normalize_question_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def normalize_skill_raw(skill: str) -> str:
    skill = skill.lower().strip()
    skill = re.sub(r"[^\w\s.#+\-]", "", skill)
    skill = skill.replace(".", "")
    skill = re.sub(r"\s+", "", skill)
    return skill
