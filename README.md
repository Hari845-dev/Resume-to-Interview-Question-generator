# AI Interview Intelligence Platform

Resume-grounded, job-aware, cost-optimized interview preparation for Cognizant NPN Hackathon.

## Architecture

- **Frontend:** Next.js 14 (React)
- **Backend:** FastAPI with thin routers + service layer
- **Database:** MongoDB
- **AI:** Google Gemini (batched, cached, key rotation)

See `interview-platform-architecture-v3.md` for the full specification.

## Prerequisites

- Python 3.11+
- Node.js 18+
- MongoDB (local or Atlas)

## Environment Variables

Copy `backend/.env.example` to `backend/.env` and configure:

```
MONGODB_URI=mongodb://localhost:27017
DATABASE_NAME=interview_platform
GEMINI_API_KEY_1=your-key
GEMINI_API_KEY_2=
GEMINI_API_KEY_3=
GEMINI_MODEL=gemini-2.0-flash
JWT_SECRET=change-me-in-production
CORS_ORIGINS=http://localhost:3000
```

Copy `frontend/.env.example` to `frontend/.env.local`:

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Backend Setup

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
pip install -r requirements.txt
python scripts/seed.py
uvicorn app.main:app --reload --port 8000
```

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000

## Database Seed

```bash
cd backend
python scripts/seed.py
```

Seeds skill aliases, initial skill questions, and ~250 aptitude questions (hand-authored, seed-time only).

## Tests

```bash
cd backend
pytest tests/ -v
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /auth/register | Register |
| POST | /auth/login | Login |
| GET | /status | System status |
| POST | /resumes | Upload resume |
| POST | /jds | Upload JD |
| GET | /jds/{resume_hash}/{jd_hash}/match | Skill matching |
| POST | /interviews/generate | Generate interview questions |
| POST | /quizzes/generate | Generate quiz |
| GET | /aptitude | Aptitude questions |
| POST | /sessions | Create session |
| POST | /sessions/{id}/answer | Submit answer |
| GET | /sessions/{id} | Get session |
| GET | /sessions/{id}/stats | Session stats |
| GET | /dashboard | Performance dashboard |

## Demo Flow

1. Register / Login
2. Upload resume → structured profile + cache
3. Upload JD → skill matching
4. Start job-specific interview → see generation summary (cache hit rate)
5. Answer questions → AI feedback with evidence
6. Run again → demonstrate cache reuse
7. Try quiz (skill cache) and aptitude (zero AI)

## Differentiator

> AI is used only where personalization creates real value — resume and project grounding, JD matching, and answer feedback. Reusable skill questions come from our cached question bank, while aptitude and verbal practice use deterministic database logic.
