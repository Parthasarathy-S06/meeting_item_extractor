from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models import ActionItem, Employee
from app.schemas import ActionItemResponse, ActionItemUpdateStatus, EmployeeResponse
from app.services.analytics import update_accountability_engine, get_predictor

router = APIRouter(prefix="/api/tasks", tags=["tasks"])

@router.get("", response_model=List[ActionItemResponse])
def get_tasks(
    status: Optional[str] = None,
    owner_id: Optional[int] = None,
    priority: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(ActionItem)
    if status:
        query = query.filter(ActionItem.status == status)
    if owner_id:
        query = query.filter(ActionItem.owner_id == owner_id)
    if priority:
        query = query.filter(ActionItem.priority == priority)
    return query.all()

@router.put("/{task_id}", response_model=ActionItemResponse)
def update_task_status(
    task_id: int,
    payload: ActionItemUpdateStatus,
    db: Session = Depends(get_db)
):
    task = db.query(ActionItem).filter(ActionItem.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    task.status = payload.status
    db.commit()
    
    # Recalculate employee accountability scores immediately
    update_accountability_engine(db)
    
    db.refresh(task)
    return task

@router.get("/predictions/high-risk", response_model=List[ActionItemResponse])
def get_high_risk_tasks(db: Session = Depends(get_db)):
    """
    Returns tasks with a high likelihood (> 60%) of missing their deadlines,
    as flagged by the ML model.
    """
    return db.query(ActionItem).filter(
        ActionItem.status == "Pending",
        ActionItem.prediction_probability > 60.0
    ).order_by(ActionItem.prediction_probability.desc()).all()

@router.get("/accountability", response_model=List[EmployeeResponse])
def get_accountability_leaderboard(db: Session = Depends(get_db)):
    """
    Triggers accountability calculations and returns employees sorted
    by their performance score.
    """
    update_accountability_engine(db)
    return db.query(Employee).order_by(Employee.accountability_score.desc()).all()
