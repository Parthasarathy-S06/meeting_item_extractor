from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
import numpy as np

from app.database import get_db
from app.models import Meeting, ActionItem, Blocker, OpenQuestion, Employee, Decision, Risk
from app.schemas import DashboardOverview, BurnoutMetrics, DecisionResponse
from app.services.analytics import calculate_burnout_risk, calculate_project_health, update_accountability_engine

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/overview", response_model=DashboardOverview)
def get_dashboard_overview(db: Session = Depends(get_db)):
    total_meetings = db.query(Meeting).count()
    open_tasks = db.query(ActionItem).filter(ActionItem.status == "Pending").count()
    active_blockers = db.query(Blocker).filter(Blocker.status == "Active").count()
    unresolved_questions = db.query(OpenQuestion).filter(OpenQuestion.resolution_status == "Unresolved").count()
    
    # Calculate average project health
    meetings = db.query(Meeting).all()
    projects = set([m.project for m in meetings if m.project])
    if projects:
        health_scores = [calculate_project_health(db, p) for p in projects]
        avg_health = sum(health_scores) / len(health_scores)
    else:
        avg_health = 100.0
        
    # Count Burnout warnings (Medium + High)
    employees = db.query(Employee).all()
    burnout_warnings = 0
    for emp in employees:
        metrics = calculate_burnout_risk(db, emp.id)
        if metrics["risk"] in ["Medium", "High"]:
            burnout_warnings += 1
            
    # Count Deadline miss warnings (probability > 60%)
    deadline_misses = db.query(ActionItem).filter(
        ActionItem.status == "Pending",
        ActionItem.prediction_probability > 60.0
    ).count()
    
    # Get recent decisions
    recent_decisions = db.query(Decision).order_by(Decision.id.desc()).limit(5).all()
    
    return {
        "total_meetings": total_meetings,
        "open_tasks": open_tasks,
        "active_blockers": active_blockers,
        "unresolved_questions": unresolved_questions,
        "project_health_score": float(avg_health),
        "burnout_warnings_count": burnout_warnings,
        "deadline_miss_warnings_count": deadline_misses,
        "recent_decisions": recent_decisions
    }

@router.get("/burnout", response_model=List[BurnoutMetrics])
def get_burnout_reports(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    reports = []
    for emp in employees:
        metrics = calculate_burnout_risk(db, emp.id)
        reports.append({
            "employee_name": emp.name,
            "burnout_risk": metrics["risk"],
            "workload_score": metrics["score"],
            "sentiment_score": emp.sentiment_score,
            "tasks_assigned": emp.tasks_assigned,
            "tasks_delayed": emp.tasks_delayed
        })
    return reports

@router.get("/productivity")
def get_productivity_trends(db: Session = Depends(get_db)):
    meetings = db.query(Meeting).order_by(Meeting.date.asc()).all()
    
    labels = [m.date for m in meetings]
    efficiency = [m.quality_score for m in meetings]
    
    decisions = []
    for m in meetings:
        dec_count = db.query(Decision).filter(Decision.meeting_id == m.id).count()
        decisions.append(dec_count)
        
    # Standard completion rate trends
    completion_rates = []
    for m in meetings:
        tasks = db.query(ActionItem).filter(ActionItem.meeting_id == m.id).all()
        if not tasks:
            completion_rates.append(100.0)
        else:
            done = sum(1 for t in tasks if t.status == "Done")
            completion_rates.append((done / len(tasks)) * 100.0)
            
    return {
        "labels": labels,
        "efficiency_scores": efficiency,
        "decision_counts": decisions,
        "task_completion_rates": completion_rates
    }

@router.get("/communication")
def get_communication_analytics(db: Session = Depends(get_db)):
    employees = db.query(Employee).all()
    
    names = [e.name for e in employees]
    talk_times = [e.talk_time_pct for e in employees]
    interruptions = [e.interruption_count for e in employees]
    questions = [e.question_count for e in employees]
    
    # Calculate health score: talk balance (entropy) and low interruptions
    # A score of 0-100 representing team cohesion
    total_interruptions = sum(interruptions)
    interruption_penalty = min(total_interruptions * 5.0, 30.0)
    
    # Balance score: standard deviation of talk times
    if talk_times:
        std_dev = float(np.std(talk_times))
        # lower std_dev means more balanced
        balance_score = max(100.0 - (std_dev * 3.0), 40.0)
    else:
        balance_score = 100.0
        
    communication_health = max(balance_score - interruption_penalty, 20.0)
    
    return {
        "names": names,
        "talk_times": talk_times,
        "interruptions": interruptions,
        "questions": questions,
        "communication_health": float(communication_health)
    }

@router.get("/quality-rankings")
def get_meeting_quality_rankings(db: Session = Depends(get_db)):
    meetings = db.query(Meeting).order_by(Meeting.quality_score.desc()).all()
    return [{
        "id": m.id,
        "title": m.title,
        "date": m.date,
        "project": m.project,
        "score": m.quality_score,
        "decision_density": m.decision_density,
        "action_item_density": m.action_item_density
    } for m in meetings]
