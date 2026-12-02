from fastapi import Request
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.backend_auth import sub_from_bearer
from app.config import settings
from app.tenant_auth import loese_owner_sub

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    echo=False,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_conn, _connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db(request: Request) -> Session:  # type: ignore[misc]
    authorization = request.headers.get("authorization", "")
    if authorization.startswith("Bearer "):
        owner_sub = sub_from_bearer(authorization)
    else:
        owner_sub = loese_owner_sub(request)

    db = SessionLocal()
    db.info["owner_sub"] = owner_sub
    try:
        yield db  # type: ignore[misc]
    finally:
        db.close()
