from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.chroma_store import get_or_create_collection
from app.database import get_db

router = APIRouter()


@router.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    db.execute(text("SELECT 1"))
    col = get_or_create_collection("default")
    col.count()
    return {"status": "ok", "sqlite": "connected", "chroma": "connected"}
