import json
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.database import Base, engine, SessionLocal
from app.models import Employee, Meeting, Statement, ActionItem, Decision, Risk, Blocker, OpenQuestion, EmployeeTaskHistory
from app.services.analytics import get_predictor, update_accountability_engine

def seed_database():
    db = SessionLocal()
    try:
        # Create all tables if they don't exist
        Base.metadata.create_all(bind=engine)
        
        # 1. Clean existing database
        db.query(EmployeeTaskHistory).delete()
        db.query(OpenQuestion).delete()
        db.query(Blocker).delete()
        db.query(Risk).delete()
        db.query(Decision).delete()
        db.query(ActionItem).delete()
        db.query(Statement).delete()
        db.query(Meeting).delete()
        db.query(Employee).delete()
        db.commit()
        
        print("Database cleared. Seeding fresh data...")

        # 2. Add Employees
        employees_data = [
            {"name": "Rahul", "role": "Employee", "workload_score": 78.5, "sentiment_score": -0.22, "burnout_risk": "Medium", "completion_rate": 84.6, "tasks_assigned": 13, "tasks_completed": 11, "tasks_delayed": 2, "avg_delay_days": 4.5, "accountability_score": 82.0, "talk_time_pct": 28.0, "interruption_count": 8, "question_count": 5},
            {"name": "Priya", "role": "Team Lead", "workload_score": 45.0, "sentiment_score": 0.65, "burnout_risk": "Low", "completion_rate": 100.0, "tasks_assigned": 8, "tasks_completed": 8, "tasks_delayed": 0, "avg_delay_days": 0.0, "accountability_score": 96.0, "talk_time_pct": 35.0, "interruption_count": 3, "question_count": 12},
            {"name": "David", "role": "Employee", "workload_score": 82.0, "sentiment_score": 0.05, "burnout_risk": "High", "completion_rate": 72.7, "tasks_assigned": 11, "tasks_completed": 8, "tasks_delayed": 3, "avg_delay_days": 6.8, "accountability_score": 70.0, "talk_time_pct": 15.0, "interruption_count": 5, "question_count": 2},
            {"name": "Sarah", "role": "Manager", "workload_score": 38.0, "sentiment_score": 0.72, "burnout_risk": "Low", "completion_rate": 95.0, "tasks_assigned": 6, "tasks_completed": 5, "tasks_delayed": 1, "avg_delay_days": 1.5, "accountability_score": 90.0, "talk_time_pct": 22.0, "interruption_count": 4, "question_count": 9},
            {"name": "Alex", "role": "Employee", "workload_score": 30.0, "sentiment_score": 0.35, "burnout_risk": "Low", "completion_rate": 90.0, "tasks_assigned": 10, "tasks_completed": 9, "tasks_delayed": 1, "avg_delay_days": 2.0, "accountability_score": 88.0, "talk_time_pct": 12.0, "interruption_count": 2, "question_count": 4},
            {"name": "James", "role": "Employee", "workload_score": 50.0, "sentiment_score": 0.12, "burnout_risk": "Low", "completion_rate": 80.0, "tasks_assigned": 10, "tasks_completed": 8, "tasks_delayed": 2, "avg_delay_days": 3.0, "accountability_score": 80.0, "talk_time_pct": 10.0, "interruption_count": 1, "question_count": 3}
        ]
        
        employees = {}
        for emp_info in employees_data:
            emp = Employee(**emp_info)
            db.add(emp)
            db.commit()
            employees[emp.name] = emp
            
        # 3. Add Meetings & Statements & Extracted Items
        
        # Meeting 1: Engineering Sync
        m1_segments = [
            {"speaker_name": "Rahul", "start_time": 10, "text": "Alright team, let's start the weekly sync. First, about the login API. I've encountered some issues with token refresh on OAuth, but I will complete the login API by Friday.", "confidence": 0.95, "category": "Action Item"},
            {"speaker_name": "Priya", "start_time": 45, "text": "Thanks Rahul. Let's make sure we have a backup strategy. We should launch the beta version on August 15, so login must be stable.", "confidence": 0.92, "category": "Decision"},
            {"speaker_name": "David", "start_time": 75, "text": "Priya, the payment gateway integration may delay the release. The third-party sandbox is constantly failing, which is a major schedule risk.", "confidence": 0.89, "category": "Risk"},
            {"speaker_name": "Priya", "start_time": 110, "text": "Okay. David, are we blocked on their support? Who can we escalate this to?", "confidence": 0.96, "category": "Question"},
            {"speaker_name": "David", "start_time": 130, "text": "Yes, we are waiting for approval on our sandbox upgrade request. I've submitted it twice, and it's a critical blocker for our subscription module.", "confidence": 0.91, "category": "Blocker"},
            {"speaker_name": "Rahul", "start_time": 160, "text": "I can help you review the API calls. I also have an open question: have we finalized the pricing model for the beta?", "confidence": 0.94, "category": "Question"},
            {"speaker_name": "Priya", "start_time": 185, "text": "No, we haven't finalized it. I will schedule a pricing sync with the product team tomorrow.", "confidence": 0.90, "category": "Action Item"},
            {"speaker_name": "David", "start_time": 215, "text": "Let's also make sure we document the security protocols. The compliance audit is coming up in September, which could be a resource risk if we fail it.", "confidence": 0.88, "category": "Risk"}
        ]
        
        m1_text = "\n".join([f"[{s['start_time']}] {s['speaker_name']}: {s['text']}" for s in m1_segments])
        
        m1 = Meeting(
            title="Weekly Engineering Sync",
            date="2026-06-05",
            duration=245,
            project="Core Auth",
            status="Completed",
            transcript_text=m1_text,
            transcript_json=json.dumps(m1_segments),
            quality_score=75.5,
            decision_density=2.45,
            action_item_density=4.90,
            participation_index=72.0,
            summary_short="Weekly Engineering Sync: Rahul promised to complete login API by Friday. Priya confirmed the beta launch target is August 15. David reported major risks on the payment gateway sandbox failing, blocking the subscription module.",
            summary_detailed="""# Detailed Sync: Weekly Engineering Sync

## Topics & Alignment
The engineering team met to sync on Q3 milestones and auth dependencies.

## Key Decisions
- **Beta Release:** Team finalized August 15 as the target launch date for Beta. (Maker: Priya)

## Active Blockers
- **AWS sandbox access:** The gateway sandbox is failing, blocking the subscription module. (Owner: David)

## Risks & Reminders
- **Schedule Risk:** Payment gateway failing might delay the launch date.
- **Resource Risk:** September compliance audit.
""",
            summary_executive="""# Executive Summary: Engineering Sync

## Key Takeaways
1. **Milestones:** Target launch date for the beta is set to August 15.
2. **Blockers:** David is blocked on the third-party payment gateway sandbox upgrades.
3. **Tasks:** Rahul owns OAuth login API completion by Friday. Priya will schedule pricing sync.
"""
        )
        db.add(m1)
        db.commit()
        
        # Add Meeting 1 Statements
        for s in m1_segments:
            db.add(Statement(meeting_id=m1.id, speaker_name=s["speaker_name"], text=s["text"], start_time=s["start_time"], category=s["category"], confidence=s["confidence"]))
            
        # Add Meeting 1 Actions
        db.add(ActionItem(meeting_id=m1.id, description="Complete the login API", owner_id=employees["Rahul"].id, deadline="2026-06-12", priority="High", status="Pending", prediction_probability=42.0, prediction_level="Medium"))
        db.add(ActionItem(meeting_id=m1.id, description="Schedule pricing sync with product team", owner_id=employees["Priya"].id, deadline="2026-06-06", priority="Medium", status="Done", prediction_probability=8.0, prediction_level="Low"))
        
        # Add Meeting 1 Decisions
        d1 = Decision(meeting_id=m1.id, description="We should launch the beta version on August 15.", maker_name="Priya", timestamp=45, project="Core Auth", importance="High")
        db.add(d1)
        
        # Add Meeting 1 Risks
        db.add(Risk(meeting_id=m1.id, description="The payment gateway integration sandbox is failing constantly, which may delay release.", risk_type="Schedule Risk", severity="High", probability=75.0))
        db.add(Risk(meeting_id=m1.id, description="The compliance audit is coming up in September, which could cause a backlog.", risk_type="Compliance Risk", severity="Medium", probability=40.0))
        
        # Add Meeting 1 Blockers
        db.add(Blocker(meeting_id=m1.id, description="Sandbox upgrade request waiting for approval, blocking the subscription module.", age_days=4, status="Active", escalated=False, date_added="2026-06-01"))
        
        # Add Meeting 1 Questions
        db.add(OpenQuestion(meeting_id=m1.id, text="Are we blocked on their sandbox support? Who can we escalate this to?", asked_by="Priya", resolution_status="Unresolved"))
        db.add(OpenQuestion(meeting_id=m1.id, text="Have we finalized the pricing model for the beta?", asked_by="Rahul", resolution_status="Unresolved"))
        db.commit()
        
        # Meeting 2: Roadmap Review
        m2_segments = [
            {"speaker_name": "Sarah", "start_time": 15, "text": "Welcome everyone. Let's align on the Q3 roadmap. First, we decided to launch on September 15. This is our firm launch date.", "confidence": 0.97, "category": "Decision"},
            {"speaker_name": "James", "start_time": 50, "text": "Wait Sarah, we just talked in the engineering sync, and we thought the launch was August 15. That is a clear decision conflict.", "confidence": 0.93, "category": "General"},
            {"speaker_name": "Sarah", "start_time": 78, "text": "Ah, we pushed it back to September 15 due to marketing readiness. Let's document this decision. The owner is Sarah.", "confidence": 0.91, "category": "Decision"},
            {"speaker_name": "Alex", "start_time": 115, "text": "Regarding database migrations, there's a compliance risk with GDPR guidelines on user data storage. We need to implement database encryption before beta.", "confidence": 0.88, "category": "Risk"},
            {"speaker_name": "James", "start_time": 140, "text": "Alex, can you take ownership of the database encryption task? The deadline is July 30.", "confidence": 0.95, "category": "Action Item"},
            {"speaker_name": "Alex", "start_time": 165, "text": "Yes, I will handle database encryption by July 30. But we have a third-party dependency: we need the AWS KMS access keys from DevOps.", "confidence": 0.92, "category": "Blocker"},
            {"speaker_name": "Sarah", "start_time": 200, "text": "Great. I will message DevOps to request KMS access keys for Alex today.", "confidence": 0.94, "category": "Action Item"}
        ]
        
        m2_text = "\n".join([f"[{s['start_time']}] {s['speaker_name']}: {s['text']}" for s in m2_segments])
        
        m2 = Meeting(
            title="Product Q3 Roadmap Review",
            date="2026-06-08",
            duration=210,
            project="Roadmap",
            status="Completed",
            transcript_text=m2_text,
            transcript_json=json.dumps(m2_segments),
            quality_score=82.0,
            decision_density=5.71,
            action_item_density=5.71,
            participation_index=68.5,
            summary_short="Roadmap Sync: Sarah announced launch delayed to September 15 due to marketing readiness. Alex flagged GDPR compliance risks requiring DB encryption. Alex is blocked on AWS KMS keys from DevOps.",
            summary_detailed="""# Detailed Sync: Product Roadmap Review

## Timeline Re-alignment
Sarah confirmed that target launch is September 15, which conflicts with previous engineering alignment (August 15).

## Strategic Decisions
- **Launch Date:** Pushed launch back to September 15. (Maker: Sarah)

## Action items
- **Database Encryption:** Alex to implement database encryption by July 30.
- **AWS KMS keys request:** Sarah to message DevOps for KMS keys access today.
""",
            summary_executive="""# Executive Summary: Roadmap Sync
1. **Launch Timeline:** Officially set to September 15. Pushed back for marketing.
2. **GDPR Action:** Alex will work on DB encryption. Requires KMS keys from James (DevOps).
"""
        )
        db.add(m2)
        db.commit()
        
        # Add Meeting 2 Statements
        for s in m2_segments:
            db.add(Statement(meeting_id=m2.id, speaker_name=s["speaker_name"], text=s["text"], start_time=s["start_time"], category=s["category"], confidence=s["confidence"]))
            
        # Add Meeting 2 Actions
        db.add(ActionItem(meeting_id=m2.id, description="Implement database encryption", owner_id=employees["Alex"].id, deadline="2026-07-30", priority="High", status="Pending", prediction_probability=22.0, prediction_level="Low"))
        db.add(ActionItem(meeting_id=m2.id, description="Request AWS KMS access keys from DevOps for Alex", owner_id=employees["Sarah"].id, deadline="2026-06-09", priority="High", status="Pending", prediction_probability=12.0, prediction_level="Low"))
        
        # Add Meeting 2 Decisions & Create CONFLICT with Meeting 1
        d2 = Decision(
            meeting_id=m2.id, 
            description="We decided to launch on September 15.", 
            maker_name="Sarah", 
            timestamp=15, 
            project="Core Auth", # set project Core Auth to trigger conflict check
            importance="High",
            has_conflict=True,
            conflict_desc="Decision conflicts with earlier agreement in Meeting 'Weekly Engineering Sync' on 2026-06-05: \"We should launch the beta version on August 15.\".",
            conflict_severity="High",
            conflict_resolution="Resolve timeline alignment between marketing and engineering. Confirm if September 15 or August 15 is the approved release gate."
        )
        db.add(d2)
        
        # Mark Meeting 1 Decision as conflicted too
        d1.has_conflict = True
        d1.conflict_desc = "Decision conflicts with subsequent alignment in Meeting 'Product Q3 Roadmap Review': \"We decided to launch on September 15.\""
        d1.conflict_severity = "High"
        d1.conflict_resolution = "Resolve timeline alignment between marketing and engineering. Confirm if September 15 or August 15 is the approved release gate."
        
        # Add Meeting 2 Risks
        db.add(Risk(meeting_id=m2.id, description="Compliance risk with GDPR guidelines on user data storage requires DB encryption.", risk_type="Compliance Risk", severity="High", probability=85.0))
        
        # Add Meeting 2 Blockers
        db.add(Blocker(meeting_id=m2.id, description="AWS KMS access keys from DevOps required before implementing database encryption.", age_days=1, status="Active", escalated=False, date_added="2026-06-08"))
        
        db.commit()

        # 4. Train predictions ML model
        print("Training RandomForest deadline prediction model...")
        predictor = get_predictor()
        predictor.train(db)
        print("ML Model trained successfully!")
        
        # 5. Populate and update employee accountability metrics cache
        update_accountability_engine(db)
        
        print("Database seeded completely!")
        
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
