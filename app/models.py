from sqlalchemy import Column, Integer, String, Float, Text, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Employee(Base):
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True)
    role = Column(String)  # Employee, Team Lead, Manager
    
    # Analytics metrics
    workload_score = Column(Float, default=0.0)      # 0 to 100
    sentiment_score = Column(Float, default=0.0)     # -1.0 to 1.0
    burnout_risk = Column(String, default="Low")     # Low, Medium, High
    completion_rate = Column(Float, default=0.0)     # 0 to 100
    
    tasks_assigned = Column(Integer, default=0)
    tasks_completed = Column(Integer, default=0)
    tasks_delayed = Column(Integer, default=0)
    avg_delay_days = Column(Float, default=0.0)
    accountability_score = Column(Float, default=0.0) # 0 to 100
    
    # Communication metrics
    talk_time_pct = Column(Float, default=0.0)       # percentage
    interruption_count = Column(Integer, default=0)
    question_count = Column(Integer, default=0)
    
    # Relationships
    action_items = relationship("ActionItem", back_populates="owner")
    task_histories = relationship("EmployeeTaskHistory", back_populates="employee")

class Meeting(Base):
    __tablename__ = "meetings"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    date = Column(String)  # YYYY-MM-DD
    duration = Column(Integer)  # seconds
    project = Column(String, index=True)
    status = Column(String, default="Completed")  # Processing, Completed
    
    transcript_text = Column(Text)
    transcript_json = Column(Text)  # JSON representation of segments
    
    summary_short = Column(Text)
    summary_detailed = Column(Text)
    summary_executive = Column(Text)
    
    # Meeting Quality Score metrics
    quality_score = Column(Float, default=0.0)        # 0 to 100
    decision_density = Column(Float, default=0.0)     # decisions per 10 mins
    action_item_density = Column(Float, default=0.0)  # action items per 10 mins
    participation_index = Column(Float, default=0.0)  # 0 to 100 balance
    
    # Relationships
    statements = relationship("Statement", back_populates="meeting", cascade="all, delete-orphan")
    action_items = relationship("ActionItem", back_populates="meeting", cascade="all, delete-orphan")
    decisions = relationship("Decision", back_populates="meeting", cascade="all, delete-orphan")
    risks = relationship("Risk", back_populates="meeting", cascade="all, delete-orphan")
    blockers = relationship("Blocker", back_populates="meeting", cascade="all, delete-orphan")
    questions = relationship("OpenQuestion", back_populates="meeting", cascade="all, delete-orphan")

class Statement(Base):
    __tablename__ = "statements"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    speaker_name = Column(String)
    text = Column(Text)
    start_time = Column(Integer)  # seconds from start
    category = Column(String)     # Action Item, Decision, Risk, Blocker, Question, General, etc.
    confidence = Column(Float)    # score between 0.0 and 1.0
    
    # Relationships
    meeting = relationship("Meeting", back_populates="statements")

class ActionItem(Base):
    __tablename__ = "action_items"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey("employees.id"))
    deadline = Column(String)     # YYYY-MM-DD
    priority = Column(String)     # Low, Medium, High
    status = Column(String, default="Pending")  # Pending, Done
    dependencies = Column(Text)   # Comma-separated items
    
    # ML Outputs
    prediction_probability = Column(Float, default=0.0)  # 0.0 to 100.0 (miss likelihood)
    prediction_level = Column(String, default="Low")     # Low, Medium, High
    
    # Relationships
    meeting = relationship("Meeting", back_populates="action_items")
    owner = relationship("Employee", back_populates="action_items")

class Decision(Base):
    __tablename__ = "decisions"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    description = Column(Text)
    maker_name = Column(String)
    timestamp = Column(Integer)   # seconds from start
    project = Column(String)
    importance = Column(String)   # Low, Medium, High
    
    # Decision conflict detection fields
    has_conflict = Column(Boolean, default=False)
    conflict_desc = Column(Text, nullable=True)
    conflict_severity = Column(String, nullable=True) # Low, Medium, High
    conflict_resolution = Column(Text, nullable=True)
    
    # Relationships
    meeting = relationship("Meeting", back_populates="decisions")

class Risk(Base):
    __tablename__ = "risks"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    description = Column(Text)
    risk_type = Column(String)    # Technical, Schedule, Budget, Resource, Security, Compliance
    severity = Column(String)     # Low, Medium, High
    probability = Column(Float)   # percentage (e.g. 75.0)
    
    # Relationships
    meeting = relationship("Meeting", back_populates="risks")

class Blocker(Base):
    __tablename__ = "blockers"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    description = Column(Text)
    age_days = Column(Integer, default=0)
    status = Column(String, default="Active")  # Active, Resolved
    escalated = Column(Boolean, default=False)
    date_added = Column(String)   # YYYY-MM-DD
    
    # Relationships
    meeting = relationship("Meeting", back_populates="blockers")

class OpenQuestion(Base):
    __tablename__ = "open_questions"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meetings.id"))
    text = Column(Text)
    asked_by = Column(String)
    resolution_status = Column(String, default="Unresolved") # Unresolved, Resolved
    resolved_date = Column(String, nullable=True)             # YYYY-MM-DD
    
    # Relationships
    meeting = relationship("Meeting", back_populates="questions")

class EmployeeTaskHistory(Base):
    __tablename__ = "employee_task_histories"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    task_type = Column(String)        # Frontend, Backend, ML, Design, DevOps
    task_complexity = Column(String)   # Low, Medium, High
    project_phase = Column(String)     # Alpha, Beta, Launch
    sentiment = Column(Float)          # speaker sentiment in meeting
    past_delay_days = Column(Integer)  # previous delays
    missed = Column(Boolean)           # Target label: Did they miss the deadline?
    
    # Relationships
    employee = relationship("Employee", back_populates="task_histories")
