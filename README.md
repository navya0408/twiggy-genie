# Twiggy Genie

## Setup
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # Windows: copy .env.example .env
    python -m scripts.seed
    uvicorn app.main:app --reload    # then open http://localhost:8000/health
