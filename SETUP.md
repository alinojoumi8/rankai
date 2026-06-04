# RankAI — Setup Guide

## Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
# Optionally add PAGESPEED_API_KEY for real Core Web Vitals

# Start the server (port 8000)
python run.py
```

API docs available at: http://localhost:8000/api/docs

## Frontend

```bash
cd app
npm install
npm run dev     # starts on port 3000
```

## Environment Variables

### backend/.env (required)
- `ANTHROPIC_API_KEY` — Your Anthropic API key (required for AI insights)
- `PAGESPEED_API_KEY` — Google PageSpeed Insights API key (optional; falls back to response time)

### app/.env (already set)
- `VITE_API_URL=http://localhost:8000/api/v1`

## Verification

1. Backend health: `curl http://localhost:8000/api/v1/health`
2. Submit analysis: `curl -X POST http://localhost:8000/api/v1/analyze -H "Content-Type: application/json" -d "{\"url\":\"https://example.com\"}"`
3. Frontend: open http://localhost:3000/analyzer, paste a URL, click Scan
