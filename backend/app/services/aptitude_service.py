import random

from fastapi import HTTPException

from app.database import get_db
from app.schemas.questions import AptitudeQuestion, AptitudeResponse
from app.utils.text import generate_id


class AptitudeService:
    async def get_questions(
        self,
        category: str | None = None,
        difficulty: str | None = None,
        limit: int = 10,
    ) -> AptitudeResponse:
        db = get_db()
        query: dict = {}
        if category:
            query["category"] = category
        if difficulty:
            query["difficulty"] = difficulty

        count = await db.aptitude_bank.count_documents(query)
        if count == 0:
            raise HTTPException(status_code=404, detail="No aptitude questions found. Run seed script.")

        pipeline = [{"$match": query}, {"$sample": {"size": min(limit, count)}}]
        cursor = db.aptitude_bank.aggregate(pipeline)

        questions: list[AptitudeQuestion] = []
        async for doc in cursor:
            questions.append(
                AptitudeQuestion(
                    question_id=str(doc["_id"]),
                    category=doc["category"],
                    difficulty=doc["difficulty"],
                    question=doc["question"],
                    options=doc["options"],
                    explanation=doc.get("explanation", ""),
                )
            )

        return AptitudeResponse(questions=questions, total=len(questions))

    async def count(self) -> int:
        db = get_db()
        return await db.aptitude_bank.count_documents({})
