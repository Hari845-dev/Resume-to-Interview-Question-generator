"""One-time seed script — safe to rerun (uses upsert / duplicate checks)."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from motor.motor_asyncio import AsyncIOMotorClient

from app.config.settings import get_settings
from app.repositories.indexes import ensure_indexes
from app.utils.text import utcnow

SKILL_ALIASES = [
    ("reactjs", "react"), ("react.js", "react"), ("reactjs", "react"),
    ("node.js", "node"), ("nodejs", "node"), ("py", "python"),
    ("python3", "python"), ("js", "javascript"), ("ts", "typescript"),
    ("postgresql", "postgres"), ("mongo", "mongodb"), ("k8s", "kubernetes"),
    ("ml", "machine learning"), ("ai", "artificial intelligence"),
    ("aws cloud", "aws"), ("gcp", "google cloud"), ("tf", "tensorflow"),
    ("sklearn", "scikit-learn"), ("cpp", "c++"), ("csharp", "c#"),
    ("flaskapi", "flask"), ("fast api", "fastapi"), ("nextjs", "next.js"),
    ("vuejs", "vue"), ("angularjs", "angular"), ("sql server", "sql"),
    ("html5", "html"), ("css3", "css"), ("restapi", "rest"),
    ("graphqlapi", "graphql"), ("redis cache", "redis"),
]

SEED_SKILL_QUESTIONS = [
    {
        "skill_tag": "python",
        "category": "technical",
        "questions": [
            {
                "question_id": "py-t-1",
                "question": "What is the difference between a list and a tuple in Python?",
                "suggested_answer": "Lists are mutable, tuples are immutable. Tuples can be used as dict keys.",
                "difficulty": "easy",
                "evidence": {"source": "skill_bank", "section": None, "reference": "python", "snippet": None},
                "source": "seed",
                "times_served": 0,
            },
            {
                "question_id": "py-t-2",
                "question": "Explain Python's GIL and its impact on multithreading.",
                "suggested_answer": "The Global Interpreter Lock allows only one thread to execute Python bytecode at a time.",
                "difficulty": "hard",
                "evidence": {"source": "skill_bank", "section": None, "reference": "python", "snippet": None},
                "source": "seed",
                "times_served": 0,
            },
        ],
    },
    {
        "skill_tag": "react",
        "category": "technical",
        "questions": [
            {
                "question_id": "react-t-1",
                "question": "What is React reconciliation and how does the virtual DOM help?",
                "suggested_answer": "Reconciliation is the process of updating the DOM by diffing virtual DOM trees.",
                "difficulty": "medium",
                "evidence": {"source": "skill_bank", "section": None, "reference": "react", "snippet": None},
                "source": "seed",
                "times_served": 0,
            },
        ],
    },
    {
        "skill_tag": "python",
        "category": "quiz",
        "questions": [
            {
                "question_id": "py-q-1",
                "question": "Which of the following is immutable in Python?",
                "suggested_answer": "Tuple is immutable.",
                "difficulty": "easy",
                "options": ["List", "Dictionary", "Set", "Tuple"],
                "correct_answer": "Tuple",
                "evidence": {"source": "skill_bank", "section": None, "reference": "python", "snippet": None},
                "source": "seed",
                "times_served": 0,
            },
        ],
    },
    {
        "skill_tag": "general",
        "category": "hr",
        "questions": [
            {
                "question_id": "hr-1",
                "question": "Tell me about a time you solved a conflict within a team.",
                "suggested_answer": "Use STAR method: Situation, Task, Action, Result with measurable outcome.",
                "difficulty": "medium",
                "evidence": {"source": "skill_bank", "section": None, "reference": "behavioral", "snippet": None},
                "source": "seed",
                "times_served": 0,
            },
        ],
    },
]


def generate_aptitude_questions() -> list[dict]:
    """Hand-authored + programmatic aptitude bank (~250 questions). Seed-time only."""
    questions: list[dict] = []

    # Quantitative - easy
    for i in range(1, 31):
        a, b = i * 3, i * 7
        correct = a + b
        questions.append({
            "category": "quantitative",
            "difficulty": "easy",
            "question": f"What is {a} + {b}?",
            "options": [str(correct), str(correct + 5), str(correct - 3), str(correct + 10)],
            "correct_answer": str(correct),
            "explanation": f"{a} + {b} = {correct}",
        })

    for i in range(1, 31):
        pct = i * 5
        base = 200
        correct = round(base * pct / 100)
        questions.append({
            "category": "quantitative",
            "difficulty": "medium",
            "question": f"What is {pct}% of {base}?",
            "options": [str(correct), str(correct + 10), str(correct - 5), str(correct + 20)],
            "correct_answer": str(correct),
            "explanation": f"{pct}% of {base} = {correct}",
        })

    for i in range(2, 22):
        correct = i * i
        questions.append({
            "category": "quantitative",
            "difficulty": "hard",
            "question": f"What is {i} squared?",
            "options": [str(correct), str(correct + i), str(correct - 1), str(correct + 2)],
            "correct_answer": str(correct),
            "explanation": f"{i}² = {correct}",
        })

    # Verbal
    synonyms = [
        ("Abundant", "Plentiful", "Scarce", "Tiny", "Weak"),
        ("Benevolent", "Kind", "Cruel", "Silent", "Rapid"),
        ("Concise", "Brief", "Lengthy", "Noisy", "Heavy"),
        ("Diligent", "Hardworking", "Lazy", "Careless", "Slow"),
        ("Eloquent", "Articulate", "Mute", "Clumsy", "Faint"),
        ("Frugal", "Thrifty", "Wasteful", "Loud", "Proud"),
        ("Gregarious", "Sociable", "Shy", "Angry", "Timid"),
        ("Humble", "Modest", "Arrogant", "Bold", "Rude"),
        ("Impartial", "Neutral", "Biased", "Eager", "Hasty"),
        ("Jubilant", "Joyful", "Gloomy", "Calm", "Tired"),
    ]
    for word, correct, w1, w2, w3 in synonyms:
        questions.append({
            "category": "verbal",
            "difficulty": "easy",
            "question": f"Choose the synonym of '{word}':",
            "options": [correct, w1, w2, w3],
            "correct_answer": correct,
            "explanation": f"{word} means {correct.lower()}.",
        })

    antonyms = [
        ("Ancient", "Modern", "Old", "Historic", "Classic"),
        ("Bold", "Timid", "Brave", "Strong", "Firm"),
        ("Complex", "Simple", "Hard", "Detailed", "Rich"),
        ("Expand", "Contract", "Grow", "Spread", "Extend"),
        ("Generous", "Stingy", "Kind", "Open", "Free"),
    ]
    for word, correct, w1, w2, w3 in antonyms:
        questions.append({
            "category": "verbal",
            "difficulty": "medium",
            "question": f"Choose the antonym of '{word}':",
            "options": [correct, w1, w2, w3],
            "correct_answer": correct,
            "explanation": f"The opposite of {word.lower()} is {correct.lower()}.",
        })

    # More verbal fill-ins
    analogies = [
        ("Doctor is to Hospital as Teacher is to ___", "School", "Student", "Book", "Class"),
        ("Pen is to Write as Knife is to ___", "Cut", "Sharp", "Kitchen", "Metal"),
        ("Bird is to Fly as Fish is to ___", "Swim", "Water", "Scale", "Ocean"),
        ("Chapter is to Book as Scene is to ___", "Play", "Actor", "Stage", "Script"),
        ("Engine is to Car as Heart is to ___", "Body", "Blood", "Beat", "Life"),
    ]
    for q, correct, w1, w2, w3 in analogies:
        questions.append({
            "category": "verbal",
            "difficulty": "hard",
            "question": q,
            "options": [correct, w1, w2, w3],
            "correct_answer": correct,
            "explanation": f"Analogy completes with {correct}.",
        })

    # Additional quantitative (unique subtraction / multiplication)
    for i in range(1, 41):
        a, b = i * 11, i * 4
        correct = a - b
        questions.append({
            "category": "quantitative",
            "difficulty": "medium",
            "question": f"What is {a} minus {b}?",
            "options": [str(correct), str(correct + 7), str(correct - 4), str(correct + 12)],
            "correct_answer": str(correct),
            "explanation": f"{a} - {b} = {correct}",
        })

    for i in range(2, 42):
        correct = i * 6
        questions.append({
            "category": "quantitative",
            "difficulty": "easy",
            "question": f"What is {i} multiplied by 6?",
            "options": [str(correct), str(correct + 6), str(correct - 6), str(correct + 3)],
            "correct_answer": str(correct),
            "explanation": f"{i} × 6 = {correct}",
        })

    # Logical sequences — each iteration uses a unique offset for variety
    for idx in range(1, 91):
        start = idx
        seq = [start, start + 3, start + 6, start + 9]
        correct = str(start + 12)
        wrongs = [str(start + 10), str(start + 14), str(start + 11)]
        diff = ["easy", "medium", "hard"][idx % 3]
        questions.append({
            "category": "logical",
            "difficulty": diff,
            "question": f"What comes next in the sequence: {', '.join(map(str, seq))}, ?",
            "options": [correct] + wrongs,
            "correct_answer": correct,
            "explanation": f"The pattern increases by 3, so the next term is {correct}.",
        })

    # Dedupe by question text
    seen = set()
    unique = []
    for q in questions:
        if q["question"] not in seen:
            seen.add(q["question"])
            unique.append(q)
    return unique[:260]


async def seed() -> None:
    settings = get_settings()
    client = AsyncIOMotorClient(settings.mongodb_uri)
    db = client[settings.database_name]

    # Temporarily set global db for ensure_indexes
    import app.database as database
    database._db = db
    database._client = client
    await ensure_indexes()

    now = utcnow()

    for raw, canonical in SKILL_ALIASES:
        await db.skill_aliases.update_one(
            {"raw": raw},
            {"$set": {"raw": raw, "canonical": canonical}},
            upsert=True,
        )
    print(f"Seeded {len(SKILL_ALIASES)} skill aliases")

    for entry in SEED_SKILL_QUESTIONS:
        await db.skill_question_bank.update_one(
            {"skill_tag": entry["skill_tag"], "category": entry["category"]},
            {
                "$setOnInsert": {
                    "skill_tag": entry["skill_tag"],
                    "category": entry["category"],
                    "questions": entry["questions"],
                    "created_at": now,
                    "updated_at": now,
                }
            },
            upsert=True,
        )
    print(f"Seeded {len(SEED_SKILL_QUESTIONS)} skill question banks")

    aptitude = generate_aptitude_questions()
    inserted = 0
    for q in aptitude:
        result = await db.aptitude_bank.update_one(
            {"question": q["question"]},
            {"$setOnInsert": {**q, "created_at": now}},
            upsert=True,
        )
        if result.upserted_id:
            inserted += 1
    total = await db.aptitude_bank.count_documents({})
    print(f"Aptitude bank: {total} total ({inserted} newly inserted)")

    client.close()
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
