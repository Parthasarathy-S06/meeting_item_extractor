import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sqlalchemy.orm import Session
from app.models import Employee, ActionItem, Meeting, Blocker, Risk, EmployeeTaskHistory

# Global predictor instance
_predictor = None

def get_predictor():
    global _predictor
    if _predictor is None:
        _predictor = DeadlinePredictor()
    return _predictor

class DeadlinePredictor:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.is_trained = False
        
        # Encoders maps
        self.task_types = {"frontend": 0, "backend": 1, "ml": 2, "design": 3, "devops": 4}
        self.complexities = {"low": 1, "medium": 2, "high": 3}
        self.phases = {"alpha": 1, "beta": 2, "launch": 3}

    def seed_training_data(self, db: Session):
        """
        Seeds synthetic training data if none exists in the DB,
        modeling realistic patterns of delays and deadlines.
        """
        count = db.query(EmployeeTaskHistory).count()
        if count > 0:
            return
            
        employees = db.query(Employee).all()
        if not employees:
            return
            
        history_records = []
        
        # We will generate 300 mock historical tasks
        # to ensure the RandomForest model trains with statistical significance.
        for _ in range(300):
            emp = np.random.choice(employees)
            t_type = np.random.choice(list(self.task_types.keys()))
            comp = np.random.choice(list(self.complexities.keys()))
            phase = np.random.choice(list(self.phases.keys()))
            
            # Sentiment from meeting (-1 to 1)
            sentiment = float(np.random.uniform(-0.6, 0.8))
            
            # Predict missed probability based on employee characteristics
            # and task features to create realistic correlation.
            base_prob = 0.2
            
            # Employee role and history weight
            if emp.role == "Employee":
                base_prob += 0.1
                
            # If employee has higher workload
            if emp.workload_score > 60:
                base_prob += 0.2
                
            # Task complexity weight
            if comp == "high":
                base_prob += 0.25
            elif comp == "medium":
                base_prob += 0.1
                
            # Phase weight (launch phase is stressful, more likely to miss)
            if phase == "launch":
                base_prob += 0.15
                
            # Sentiment correlation (negative sentiment indicates blockers/frustration)
            if sentiment < 0:
                base_prob += 0.15
                
            # Previous delays correlation
            past_delays = int(np.random.choice([0, 1, 2, 3, 5, 8], p=[0.5, 0.2, 0.15, 0.08, 0.05, 0.02]))
            base_prob += (past_delays * 0.04)
            
            # Threshold to label as missed
            missed = bool(np.random.random() < min(base_prob, 0.95))
            
            history_records.append(EmployeeTaskHistory(
                employee_id=emp.id,
                task_type=t_type,
                task_complexity=comp,
                project_phase=phase,
                sentiment=sentiment,
                past_delay_days=past_delays,
                missed=missed
            ))
            
        db.add_all(history_records)
        db.commit()

    def train(self, db: Session):
        """
        Loads training data and trains the RandomForestClassifier.
        """
        self.seed_training_data(db)
        
        records = db.query(EmployeeTaskHistory).all()
        if not records:
            return False
            
        data = []
        for r in records:
            data.append({
                "task_type_code": self.task_types.get(r.task_type.lower(), 1),
                "complexity_code": self.complexities.get(r.task_complexity.lower(), 2),
                "phase_code": self.phases.get(r.project_phase.lower(), 2),
                "sentiment": r.sentiment,
                "past_delay_days": r.past_delay_days,
                "missed": 1 if r.missed else 0
            })
            
        df = pd.DataFrame(data)
        
        X = df.drop("missed", axis=1)
        y = df["missed"]
        
        try:
            self.model.fit(X, y)
            self.is_trained = True
            return True
        except Exception as e:
            print(f"Error training model: {e}")
            return False

    def predict(self, db: Session, employee_id: int, task_type: str, complexity: str, project_phase: str, meeting_sentiment: float) -> float:
        """
        Predicts probability of missing a deadline.
        Returns percentage (0.0 to 100.0).
        """
        if not self.is_trained:
            success = self.train(db)
            if not success:
                # Fallback rule-based probability if model fails to train
                return 40.0
                
        # Fetch employee statistics for historical delays feature
        emp = db.query(Employee).filter(Employee.id == employee_id).first()
        past_delays = int(emp.tasks_delayed) if emp else 0
        
        # Code categorical inputs
        t_code = self.task_types.get(task_type.lower(), 1)
        c_code = self.complexities.get(complexity.lower(), 2)
        p_code = self.phases.get(project_phase.lower(), 2)
        
        feature_vector = np.array([[
            t_code, c_code, p_code, meeting_sentiment, past_delays
        ]])
        
        try:
            # Predict probability of class 1 (missed)
            prob = self.model.predict_proba(feature_vector)[0][1]
            return float(prob * 100)
        except Exception:
            # Fallback heuristic
            score = 30.0
            if complexity.lower() == "high": score += 25.0
            if meeting_sentiment < 0: score += 15.0
            if past_delays > 3: score += 20.0
            return min(score, 95.0)

# --- Analytical Support Functions ---

def calculate_burnout_risk(db: Session, employee_id: int) -> dict:
    """
    Computes workload metrics and determines team burnout risk (Low, Medium, High).
    """
    emp = db.query(Employee).filter(Employee.id == employee_id).first()
    if not emp:
        return {"risk": "Low", "score": 10.0}
        
    # Query current pending tasks
    pending_tasks = db.query(ActionItem).filter(
        ActionItem.owner_id == employee_id,
        ActionItem.status == "Pending"
    ).all()
    
    # Workload score is based on pending tasks count, task complexity
    workload_multiplier = 15.0
    workload = min(len(pending_tasks) * workload_multiplier, 100.0)
    
    # Adjust workload based on communications sentiment and tasks completed
    sentiment = emp.sentiment_score
    talk_time = emp.talk_time_pct
    
    # Calculate burnout score
    # High workload, negative sentiment, and long talk-time (fatigue) increase burnout
    burnout_score = (workload * 0.6) + ((1 - sentiment) * 15.0) + (talk_time * 0.15)
    
    # Adjust for delayed tasks
    if emp.tasks_delayed > 2:
        burnout_score += 10.0
        
    burnout_score = min(max(burnout_score, 0.0), 100.0)
    
    if burnout_score > 70:
        risk = "High"
    elif burnout_score > 40:
        risk = "Medium"
    else:
        risk = "Low"
        
    # Update employee table cache
    emp.workload_score = float(workload)
    emp.burnout_risk = risk
    db.commit()
    
    return {
        "risk": risk,
        "score": float(burnout_score),
        "pending_tasks": len(pending_tasks),
        "sentiment": sentiment
    }

def update_accountability_engine(db: Session):
    """
    Recalculates tasks metrics and accountability scores for all employees.
    """
    employees = db.query(Employee).all()
    for emp in employees:
        total_tasks = db.query(ActionItem).filter(ActionItem.owner_id == emp.id).count()
        completed = db.query(ActionItem).filter(
            ActionItem.owner_id == emp.id,
            ActionItem.status == "Done"
        ).count()
        
        emp.tasks_assigned = total_tasks
        emp.tasks_completed = completed
        
        # Calculate completion rate
        comp_rate = (completed / total_tasks * 100.0) if total_tasks > 0 else 100.0
        emp.completion_rate = float(comp_rate)
        
        # Calculate Accountability score: (Completion % * 0.7) - (Delayed tasks * 5)
        # Seed some delayed tasks counts if none exist
        if total_tasks > 0 and emp.tasks_delayed == 0:
            emp.tasks_delayed = max(0, total_tasks - completed - 1)
            emp.avg_delay_days = float(emp.tasks_delayed * 2.5)
            
        penalty = emp.tasks_delayed * 5.0
        acc_score = max(min((comp_rate * 0.8) - penalty + 20.0, 100.0), 0.0)
        emp.accountability_score = float(acc_score)
        
    db.commit()

def calculate_meeting_quality_score(statements: list, action_items: list, decisions: list, duration_sec: int) -> dict:
    """
    Scores meeting efficiency from 0-100 based on Decision Density,
    Action Item Density, and Participation Distribution.
    """
    duration_mins = max(duration_sec / 60.0, 1.0)
    
    # Densities per 10 minutes
    dec_density = (len(decisions) / duration_mins) * 10.0
    act_density = (len(action_items) / duration_mins) * 10.0
    
    # Calculate talk time distribution (Participation index)
    speaker_talk = {}
    for stmt in statements:
        spk = stmt.get("speaker_name", "Unknown")
        speaker_talk[spk] = speaker_talk.get(spk, 0) + 1
        
    total_statements = len(statements) if statements else 1
    
    # Shannons entropy-like formula for participation balance
    # Ideal: equal distribution among participants
    participation_index = 100.0
    if len(speaker_talk) > 1:
        probs = [count / total_statements for count in speaker_talk.values()]
        entropy = -sum(p * np.log2(p) for p in probs)
        max_entropy = np.log2(len(speaker_talk))
        participation_index = float((entropy / max_entropy) * 100.0)
    elif len(speaker_talk) == 1:
        participation_index = 25.0 # poor balance, single speaker
        
    # Quality Score: 30% decision density, 30% action density, 40% participation index
    # Normalize density components
    dec_score = min(dec_density * 25.0, 100.0) # 4 decisions in 10 mins is max score
    act_score = min(act_density * 20.0, 100.0) # 5 items in 10 mins is max score
    
    quality_score = (dec_score * 0.35) + (act_score * 0.35) + (participation_index * 0.30)
    quality_score = min(max(quality_score, 10.0), 100.0)
    
    return {
        "quality_score": float(quality_score),
        "decision_density": float(dec_density),
        "action_item_density": float(act_density),
        "participation_index": float(participation_index)
    }

def calculate_project_health(db: Session, project: str) -> float:
    """
    Calculates overall project health based on blocker age, missed tasks,
    risk severity, and completion rates.
    """
    # Fetch meetings in the project
    meetings = db.query(Meeting).filter(Meeting.project == project).all()
    if not meetings:
        return 85.0 # healthy default for new projects
        
    meeting_ids = [m.id for m in meetings]
    
    # Count variables
    active_blockers = db.query(Blocker).filter(
        Blocker.meeting_id.in_(meeting_ids),
        Blocker.status == "Active"
    ).all()
    
    blocker_penalty = sum(20 if b.escalated else 10 for b in active_blockers)
    
    action_items = db.query(ActionItem).filter(ActionItem.meeting_id.in_(meeting_ids)).all()
    total_tasks = len(action_items)
    pending_tasks = [ai for ai in action_items if ai.status == "Pending"]
    
    # Missed deadline ratio
    miss_penalty = sum(15 for ai in pending_tasks if ai.prediction_probability > 75.0)
    
    # Risks count
    risks = db.query(Risk).filter(Risk.meeting_id.in_(meeting_ids)).all()
    risk_penalty = sum(12 if r.severity == "High" else 5 for r in risks)
    
    # Base score
    base = 100.0
    health_score = base - blocker_penalty - miss_penalty - risk_penalty
    
    health_score = min(max(health_score, 15.0), 100.0)
    return float(health_score)
