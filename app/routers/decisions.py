from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models import Decision
from app.schemas import DecisionResponse

router = APIRouter(prefix="/api/decisions", tags=["decisions"])

@router.get("", response_model=List[DecisionResponse])
def get_decisions(
    project: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Decision)
    if project:
        query = query.filter(Decision.project == project)
    return query.order_by(Decision.id.desc()).all()

@router.get("/conflicts", response_model=List[DecisionResponse])
def get_conflicting_decisions(db: Session = Depends(get_db)):
    """
    Returns decisions that are flagged as conflicting.
    """
    return db.query(Decision).filter(Decision.has_conflict == True).all()
