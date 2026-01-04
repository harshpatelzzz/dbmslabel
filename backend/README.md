# NeuroSupport Backend

AI-driven mental health support platform backend API.

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Run database migrations:**
   ```bash
   alembic upgrade head
   ```

4. **Run the server:**
   ```bash
   uvicorn app.main:app --reload
   ```

## Docker Setup

```bash
docker-compose up -d
```

## API Documentation

Once the server is running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
backend/
├── app/
│   ├── core/          # Core configuration and utilities
│   ├── auth/           # Authentication module
│   ├── models/         # SQLAlchemy models
│   ├── schemas/        # Pydantic schemas
│   └── main.py         # FastAPI application
├── alembic/            # Database migrations
└── requirements.txt    # Python dependencies
```

