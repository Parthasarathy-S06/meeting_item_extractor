from sqlalchemy.orm import Session
from app.models import Meeting, Employee, ActionItem, Decision, Risk, Blocker

def build_knowledge_graph(db: Session) -> dict:
    """
    Queries database entities and builds a nodes & links graph representation.
    """
    nodes = []
    links = []
    
    # Track added nodes to avoid duplicates
    added_nodes = set()
    
    def add_node(node_id: str, label: str, node_type: str, val: int = 15):
        if node_id not in added_nodes:
            nodes.append({
                "id": node_id,
                "label": label,
                "type": node_type,
                "val": val
            })
            added_nodes.add(node_id)
            
    def add_link(source_id: str, target_id: str, edge_label: str):
        # Only add link if both source and target exist
        if source_id in added_nodes and target_id in added_nodes:
            links.append({
                "source": source_id,
                "target": target_id,
                "label": edge_label
            })

    # 1. Fetch and Add Projects (Derived from meetings and decisions)
    meetings = db.query(Meeting).all()
    projects = set([m.project for m in meetings if m.project])
    for proj in projects:
        add_node(f"proj_{proj}", proj, "Project", val=30)
        
    # 2. Fetch and Add Meetings
    for m in meetings:
        meeting_id = f"meet_{m.id}"
        add_node(meeting_id, m.title, "Meeting", val=22)
        # Connect meeting to project
        if m.project:
            add_link(meeting_id, f"proj_{m.project}", "ASSOCIATED_WITH")
            
    # 3. Fetch and Add Employees
    employees = db.query(Employee).all()
    for emp in employees:
        emp_id = f"emp_{emp.id}"
        add_node(emp_id, emp.name, "Employee", val=25)
        
    # 4. Fetch and Add Action Items
    action_items = db.query(ActionItem).all()
    for ai in action_items:
        ai_id = f"task_{ai.id}"
        label = ai.description[:35] + "..." if len(ai.description) > 35 else ai.description
        add_node(ai_id, label, "Task", val=12)
        
        # Connect Task to Meeting
        add_link(ai_id, f"meet_{ai.meeting_id}", "CREATED_IN")
        # Connect Task to Owner
        if ai.owner_id:
            add_link(f"emp_{ai.owner_id}", ai_id, "OWNER_OF")
            
    # 5. Fetch and Add Decisions
    decisions = db.query(Decision).all()
    for d in decisions:
        dec_id = f"dec_{d.id}"
        label = d.description[:35] + "..." if len(d.description) > 35 else d.description
        add_node(dec_id, label, "Decision", val=18)
        
        # Connect Decision to Meeting
        add_link(dec_id, f"meet_{d.meeting_id}", "DECIDED_IN")
        
        # Connect Decision to Maker (match by name)
        for emp in employees:
            if emp.name == d.maker_name:
                add_link(f"emp_{emp.id}", dec_id, "DECIDED_BY")
                
        # Connect Decision to Project
        if d.project:
            add_link(dec_id, f"proj_{d.project}", "APPLIES_TO")
            
    # 6. Fetch and Add Risks
    risks = db.query(Risk).all()
    for r in risks:
        risk_id = f"risk_{r.id}"
        label = r.description[:35] + "..." if len(r.description) > 35 else r.description
        add_node(risk_id, f"[{r.risk_type}] {label}", "Risk", val=14)
        
        # Connect Risk to Meeting
        add_link(risk_id, f"meet_{r.meeting_id}", "DISCUSSED_IN")
        
    # 7. Fetch and Add Blockers
    blockers = db.query(Blocker).all()
    for b in blockers:
        block_id = f"blocker_{b.id}"
        label = b.description[:35] + "..." if len(b.description) > 35 else b.description
        add_node(block_id, label, "Blocker", val=15)
        
        # Connect Blocker to Meeting
        add_link(block_id, f"meet_{b.meeting_id}", "RAISED_IN")
        
        # Heuristically connect blockers to tasks they mention
        for ai in action_items:
            # Simple keyword overlap
            desc_words = set(ai.description.lower().split())
            block_words = set(b.description.lower().split())
            overlap = desc_words.intersection(block_words) - {'and', 'the', 'for', 'api', 'with', 'to', 'in', 'our', 'we'}
            if overlap:
                add_link(block_id, f"task_{ai.id}", "BLOCKS")

    return {
        "nodes": nodes,
        "links": links
    }
