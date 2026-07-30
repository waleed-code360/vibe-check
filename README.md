# VibeCheck

VibeCheck will help developers understand public GitHub repositories, with a
focus on AI-assisted and vibe-coded projects.

This repository contains **Phase 2**: a responsive landing page, FastAPI health
endpoint, and basic analysis of public GitHub repositories. Repository code is
never executed and temporary downloads are deleted after each request.

## Project structure

```text
vibecheck/
├── frontend/   # Next.js, TypeScript, and Tailwind CSS
├── backend/    # FastAPI application
├── scanner/    # Reserved for deeper future scanning
├── docs/       # Phase scope documentation
├── .gitignore
└── README.md
```

## Prerequisites

- Node.js 20.9 or newer
- npm
- Python 3.11 or newer

## Install

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
```

### Backend (Windows PowerShell)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, run this once in the
current PowerShell window and then activate it again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Run locally

Use two PowerShell windows.

### Terminal 1: backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Terminal 2: frontend

```powershell
cd frontend
npm run dev
```

Open:

- Frontend: http://localhost:3000
- Backend health: http://127.0.0.1:8000/health
- FastAPI documentation: http://127.0.0.1:8000/docs

The landing page includes a backend connection indicator. With both servers
running, it should show that the API is connected.

## Phase 2 API

### `GET /health`

Returns:

```json
{
  "status": "ok"
}
```

### `POST /api/analyze`

Accepts a JSON body containing `repository_url`. It validates a standard public
GitHub URL, downloads the default branch within configured safety limits,
analyzes supported source extensions and project manifests, and returns a
structured project overview.

## Test

From `backend` with the virtual environment active:

```powershell
python -m pytest
```

Phase 2 does not execute repository code, install dependencies, use AI, scan for
vulnerabilities, persist repository data, or support private repositories.
