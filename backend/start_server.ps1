# Start NeuroSupport Backend Server
Write-Host "Starting NeuroSupport Backend..." -ForegroundColor Green

# Check if .env exists
if (-not (Test-Path .env)) {
    Write-Host "Creating .env file..." -ForegroundColor Yellow
    @"
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/neurosupport
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/neurosupport
SECRET_KEY=your-secret-key-change-in-production-min-32-characters-long-enough
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=7
ENVIRONMENT=development
DEBUG=True
API_V1_PREFIX=/api/v1
CORS_ORIGINS=http://localhost:3000,http://localhost:3001
ML_SERVICE_URL=http://localhost:8001
ML_MODEL_NAME=distilbert-base-uncased-emotion
"@ | Out-File -FilePath .env -Encoding utf8
}

# Check database connection
Write-Host "Checking database connection..." -ForegroundColor Yellow
docker ps | Select-String "neurosupport_db"

# Start server
Write-Host "Starting server on http://localhost:8002..." -ForegroundColor Green
python -m uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload

