"""Quick script to check database tables."""
from sqlalchemy import create_engine, inspect, text
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL_SYNC)
inspector = inspect(engine)
tables = inspector.get_table_names()

if tables:
    print(f"Found {len(tables)} tables: {', '.join(tables)}")
else:
    print("No tables found. Run migrations: alembic upgrade head")


