from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List
import json
import os
from datetime import datetime

from app.database import get_db
from app.models import Meeting, Statement, ActionItem, Decision, Risk, Blocker, OpenQuestion, Employee
from app.schemas import MeetingResponse, MeetingDetailResponse, MeetingCreate
from app.services.speech import parse_transcript_text, generate_mock_audio_transcript
from app.services.nlp import analyze_and_extract, generate_meeting_summaries
from app.services.analytics import calculate_meeting_quality_score, get_predictor
from app.services.vector_store import vector_store

router = APIRouter(prefix="/api/meetings", tags=["meetings"])

def detect_decision_conflicts(db: Session, new_decision: Decision):
    """
    Compares the new decision against previous decisions in the DB.
    Flags conflicts on dates, milestones, or owners within the same project.
    """
    previous_decisions = db.query(Decision).filter(
        Decision.project == new_decision.project,
        Decision.id != new_decision.id
    ).all()
    
    new_desc = new_decision.description.lower()
    
    for prev in previous_decisions:
        prev_desc = prev.description.lower()
        
        # Check if both decisions talk about "launch" or "release" or "beta"
        is_launch_topic = any(k in new_desc for k in ["launch", "release", "beta"]) and \
                          any(k in prev_desc for k in ["launch", "release", "beta"])
                          
        # Check if they have conflicting dates
        # Search for date-like words in both descriptions
        months_patterns = ["august", "september", "july", "october", "aug", "sep", "jul", "oct", "15", "30"]
        has_common_topic = any(word in new_desc and word in prev_desc for word in ["pricing", "auth", "security", "database", "gateway"])
        
        if is_launch_topic or has_common_topic:
            # Check if there are different dates or metrics mentioned
            date_matches_new = re_dates(new_desc)
            date_matches_prev = re_dates(prev_desc)
            
            if date_matches_new and date_matches_prev and date_matches_new != date_matches_prev:
                # Conflict detected!
                new_decision.has_conflict = True
                new_decision.conflict_desc = f"Decision conflicts with earlier agreement in Meeting '{prev.meeting.title}' on {prev.meeting.date}: \"{prev.description}\"."
                new_decision.conflict_severity = "High"
                new_decision.conflict_resolution = f"Resolve timeline alignment between marketing and engineering. Confirm if {date_matches_new[0].capitalize()} or {date_matches_prev[0].capitalize()} is the approved release gate."
                
                prev.has_conflict = True
                prev.conflict_desc = f"Decision conflicts with subsequent alignment in Meeting '{new_decision.meeting.title}': \"{new_decision.description}\"."
                prev.conflict_severity = "High"
                db.commit()
                break

def re_dates(text: str) -> list:
    """Helper to extract dates mentioned in text"""
    # Simple regex to catch months + days
    matches = re.findall(r"(?:january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\s+\d{1,2}", text)
    return matches

import re

@router.get("", response_model=List[MeetingResponse])
def get_meetings(db: Session = Depends(get_db)):
    return db.query(Meeting).order_by(Meeting.date.desc()).all()

@router.get("/{meeting_id}", response_model=MeetingDetailResponse)
def get_meeting_detail(meeting_id: int, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting

@router.post("/upload", response_model=MeetingDetailResponse)
async def upload_meeting(
    file: UploadFile = File(...),
    title: str = Form(...),
    project: str = Form(...),
    meeting_date: str = Form(None),
    db: Session = Depends(get_db)
):
    # Set default date if none provided
    if not meeting_date:
        meeting_date = datetime.now().strftime("%Y-%m-%d")
        
    filename = file.filename
    content_type = file.content_type
    
    # Read content
    contents = await file.read()
    
    segments = []
    
    # 1. Speech Processing / Transcript Generation
    # Check if text file (transcript, exports) or audio
    if filename.endswith(".txt") or filename.endswith(".csv") or "text" in content_type:
        text_str = contents.decode("utf-8", errors="ignore")
        segments = parse_transcript_text(text_str)
    else:
        # Audio / Video upload
        # Emulate STT engine with mock segments
        segments = generate_mock_audio_transcript(filename)
        
    if not segments:
        raise HTTPException(status_code=400, detail="Could not parse statements from uploaded file.")
        
    # Compile entire transcript text for database storage
    full_transcript_text = "\n".join([f"[{int_to_time(s['start_time'])}] {s['speaker_name']}: {s['text']}" for s in segments])
    
    # 2. Semantic Conversation Analysis
    extracted = analyze_and_extract(segments, meeting_date)
    
    # 3. Create Meeting Record
    duration = max([s["start_time"] for s in segments]) + 30 if segments else 0
    
    meeting = Meeting(
        title=title,
        date=meeting_date,
        project=project,
        duration=duration,
        status="Completed",
        transcript_text=full_transcript_text,
        transcript_json=json.dumps(segments)
    )
    db.add(meeting)
    db.commit() # commit to get meeting ID
    
    # 4. Save Statements
    for s in extracted["parsed_statements"]:
        stmt = Statement(
            meeting_id=meeting.id,
            speaker_name=s["speaker_name"],
            text=s["text"],
            start_time=s["start_time"],
            category=s["category"],
            confidence=s["confidence"]
        )
        db.add(stmt)
        
    # 5. Process and Save Decisions & Detect Conflicts
    for d in extracted["decisions"]:
        decision = Decision(
            meeting_id=meeting.id,
            description=d["description"],
            maker_name=d["maker_name"],
            timestamp=d["timestamp"],
            project=project,
            importance=d["importance"]
        )
        db.add(decision)
        db.commit() # commit to get decision ID
        detect_decision_conflicts(db, decision)
        
    # 6. Process and Save Action Items & Predict Deadline Miss
    predictor = get_predictor()
    for ai in extracted["action_items"]:
        # Find or create Owner employee
        owner = db.query(Employee).filter(Employee.name == ai["owner_name"]).first()
        if not owner:
            owner = Employee(name=ai["owner_name"], role="Employee", workload_score=20.0, sentiment_score=0.5)
            db.add(owner)
            db.commit()
            
        # Predict miss probability using ML Random Forest
        miss_prob = predictor.predict(
            db=db,
            employee_id=owner.id,
            task_type="backend" if "api" in ai["description"].lower() or "auth" in ai["description"].lower() else "frontend",
            complexity="high" if ai["priority"] == "High" else "medium",
            project_phase="beta" if "beta" in title.lower() or "beta" in project.lower() else "alpha",
            meeting_sentiment=owner.sentiment_score
        )
        
        level = "Low"
        if miss_prob > 70.0:
            level = "High"
        elif miss_prob > 40.0:
            level = "Medium"
            
        action_item = ActionItem(
            meeting_id=meeting.id,
            description=ai["description"],
            owner_id=owner.id,
            deadline=ai["deadline"],
            priority=ai["priority"],
            status="Pending",
            dependencies=ai["dependencies"],
            prediction_probability=float(miss_prob),
            prediction_level=level
        )
        db.add(action_item)
        
    # 7. Save Risks, Blockers, Questions
    for r in extracted["risks"]:
        risk = Risk(
            meeting_id=meeting.id,
            description=r["description"],
            risk_type=r["risk_type"],
            severity=r["severity"],
            probability=r["probability"]
        )
        db.add(risk)
        
    for b in extracted["blockers"]:
        blocker = Blocker(
            meeting_id=meeting.id,
            description=b["description"],
            age_days=b["age_days"],
            status=b["status"],
            escalated=b["escalated"],
            date_added=b["date_added"]
        )
        db.add(blocker)
        
    for q in extracted["questions"]:
        question = OpenQuestion(
            meeting_id=meeting.id,
            text=q["text"],
            asked_by=q["asked_by"],
            resolution_status=q["resolution_status"],
            resolved_date=q["resolved_date"]
        )
        db.add(question)
        
    # 8. Calculate Meeting Quality Score
    quality = calculate_meeting_quality_score(
        statements=extracted["parsed_statements"],
        action_items=extracted["action_items"],
        decisions=extracted["decisions"],
        duration_sec=duration
    )
    meeting.quality_score = quality["quality_score"]
    meeting.decision_density = quality["decision_density"]
    meeting.action_item_density = quality["action_item_density"]
    meeting.participation_index = quality["participation_index"]
    
    # 9. Generate Summaries
    summaries = generate_meeting_summaries(title, extracted)
    meeting.summary_short = summaries["short"]
    meeting.summary_detailed = summaries["detailed"]
    meeting.summary_executive = summaries["executive"]
    
    db.commit()
    db.refresh(meeting)
    
    # 10. Re-fit Local Vector Store semantic index
    vector_store.build_index(db)
    
    return meeting

def int_to_time(sec: int) -> str:
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"
