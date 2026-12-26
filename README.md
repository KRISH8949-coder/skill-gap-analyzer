# analyze.it

A resume analyzer that compares your resume with a job description, shows your skill gaps and helps you plan what to learn.

## Features
- Sign up and log in; each user sees only their own reports
- PDF resume upload, with a rule-based check that rejects other documents
- Match score (70% skill overlap, 30% text similarity)
- Matched and missing skills, with a learning roadmap and practice questions
- Resume health check, report history and A4 PDF download

## Tech stack
React, Vite, FastAPI, spaCy, Sentence Transformers, SQLAlchemy, ReportLab. Uses SQLite locally and supports PostgreSQL through `DATABASE_URL`.

## Run locally (Windows)

Backend:

    cd backend
    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m uvicorn main:app --reload

Frontend, in a second terminal:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173.

## Limitations
- The score is a guide, not an employer's ATS result
- Only skills in the built-in list are detected
- Scanned (image) resumes can't be read
- No password reset or email verification yet

## Author
Built by Krish Chotia. [X: @KrishDevX](https://x.com/KrishDevX)

© 2026 Krish Chotia. All rights reserved.
