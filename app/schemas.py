from pydantic import BaseModel, Field
from typing import List, Optional

# --- Statement Schemas ---
class StatementBase(BaseModel):
    speaker_name: str
    text: str
    start_time: int
    category: str
    confidence: float

class StatementResponse(StatementBase):
    id: int
    meeting_id: int

    class Config:
        from_attributes = True

# --- Employee Schemas ---
class EmployeeBase(BaseModel):
    name: str
    role: str

class EmployeeResponse(EmployeeBase):
    id: int
    workload_score: float
    sentiment_score: float
    burnout_risk: str
    completion_rate: float
    tasks_assigned: int
    tasks_completed: int
    tasks_delayed: int
    avg_delay_days: float
    accountability_score: float
    talk_time_pct: float
    interruption_count: int
    question_count: int

    class Config:
        from_attributes = True

# --- Action Item Schemas ---
class ActionItemBase(BaseModel):
    description: str
    deadline: str
    priority: str
    dependencies: Optional[str] = ""

class ActionItemCreate(ActionItemBase):
    owner_name: str
    meeting_id: int

class ActionItemUpdateStatus(BaseModel):
    status: str

class ActionItemResponse(ActionItemBase):
    id: int
    meeting_id: int
    owner_id: int
    owner: EmployeeResponse
    status: str
    prediction_probability: float
    prediction_level: str

    class Config:
        from_attributes = True

# --- Decision Schemas ---
class DecisionBase(BaseModel):
    description: str
    maker_name: str
    timestamp: int
    project: str
    importance: str

class DecisionResponse(DecisionBase):
    id: int
    meeting_id: int
    has_conflict: bool
    conflict_desc: Optional[str] = None
    conflict_severity: Optional[str] = None
    conflict_resolution: Optional[str] = None

    class Config:
        from_attributes = True

# --- Risk Schemas ---
class RiskBase(BaseModel):
    description: str
    risk_type: str
    severity: str
    probability: float

class RiskResponse(RiskBase):
    id: int
    meeting_id: int

    class Config:
        from_attributes = True

# --- Blocker Schemas ---
class BlockerBase(BaseModel):
    description: str
    age_days: int
    status: str
    escalated: bool
    date_added: str

class BlockerUpdateStatus(BaseModel):
    status: str
    escalated: Optional[bool] = None

class BlockerResponse(BlockerBase):
    id: int
    meeting_id: int

    class Config:
        from_attributes = True

# --- Open Question Schemas ---
class OpenQuestionBase(BaseModel):
    text: str
    asked_by: str
    resolution_status: str
    resolved_date: Optional[str] = None

class OpenQuestionUpdate(BaseModel):
    resolution_status: str
    resolved_date: Optional[str] = None

class OpenQuestionResponse(OpenQuestionBase):
    id: int
    meeting_id: int

    class Config:
        from_attributes = True

# --- Meeting Schemas ---
class MeetingBase(BaseModel):
    title: str
    date: str
    duration: int
    project: str

class MeetingCreate(MeetingBase):
    transcript_text: str

class MeetingResponse(MeetingBase):
    id: int
    status: str
    quality_score: float
    decision_density: float
    action_item_density: float
    participation_index: float

    class Config:
        from_attributes = True

class MeetingDetailResponse(MeetingResponse):
    transcript_text: Optional[str] = None
    transcript_json: Optional[str] = None
    summary_short: Optional[str] = None
    summary_detailed: Optional[str] = None
    summary_executive: Optional[str] = None
    
    statements: List[StatementResponse] = []
    action_items: List[ActionItemResponse] = []
    decisions: List[DecisionResponse] = []
    risks: List[RiskResponse] = []
    blockers: List[BlockerResponse] = []
    questions: List[OpenQuestionResponse] = []

    class Config:
        from_attributes = True

# --- Analytics Response Schemas ---
class DashboardOverview(BaseModel):
    total_meetings: int
    open_tasks: int
    active_blockers: int
    unresolved_questions: int
    project_health_score: float
    burnout_warnings_count: int
    deadline_miss_warnings_count: int
    recent_decisions: List[DecisionResponse]

class BurnoutMetrics(BaseModel):
    employee_name: str
    burnout_risk: str
    workload_score: float
    sentiment_score: float
    tasks_assigned: int
    tasks_delayed: int

class ProductivityTrends(BaseModel):
    labels: List[str]
    efficiency_scores: List[float]
    decision_counts: List[int]
    task_completion_rates: List[float]

# --- RAG / Search Schemas ---
class SearchQuery(BaseModel):
    query: str
    category_filter: Optional[str] = None # 'Decision', 'ActionItem', 'Risk', 'Blocker', 'Question', etc.

class SearchResultItem(BaseModel):
    score: float
    category: str
    text: str
    speaker: str
    meeting_id: int
    meeting_title: str
    timestamp: int

class SearchQueryResponse(BaseModel):
    query: str
    answer: str # LLM generated summary based on retrieved items
    results: List[SearchResultItem]

# --- Knowledge Graph Schemas ---
class GraphNode(BaseModel):
    id: str
    label: str
    type: str # 'Meeting', 'Employee', 'Project', 'Task', 'Decision', 'Risk'
    val: int # visual size weight

class GraphEdge(BaseModel):
    source: str
    target: str
    label: str # 'OWNER_OF', 'DECIDED_IN', 'DISCUSSED_IN', 'BLOCKED_BY', 'ASSOCIATED_WITH'

class KnowledgeGraphResponse(BaseModel):
    nodes: List[GraphNode]
    links: List[GraphEdge]
    
# --- Decision Conflict Schemas ---
class DecisionConflict(BaseModel):
    original_id: int
    original_decision: str
    original_meeting: str
    original_date: str
    conflicting_id: int
    conflicting_decision: str
    conflicting_meeting: str
    conflicting_date: str
    severity: str
    resolution: str
