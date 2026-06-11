import re
from datetime import datetime, timedelta

# List of known team members
TEAM_MEMBERS = ["Rahul", "Priya", "David", "Sarah", "Alex", "James"]

# Regex templates for date parsing
DAYS_OF_WEEK = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6
}
MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12
}

def parse_deadline(text: str, meeting_date_str: str = "2026-06-11") -> str:
    """
    Parses deadline statements like 'by Friday', 'on August 15', 'tomorrow', 'by July 30'
    Returns YYYY-MM-DD. Defaults to 7 days from meeting date if not found.
    """
    ref_date = datetime.strptime(meeting_date_str, "%Y-%m-%d")
    text_lower = text.lower()
    
    # Check 'tomorrow'
    if "tomorrow" in text_lower:
        return (ref_date + timedelta(days=1)).strftime("%Y-%m-%d")
        
    # Check 'by Friday', 'on Tuesday', etc.
    for day, day_num in DAYS_OF_WEEK.items():
        if f"by {day}" in text_lower or f"on {day}" in text_lower or day in text_lower:
            curr_day = ref_date.weekday()
            days_ahead = day_num - curr_day
            if days_ahead <= 0:  # Target day is next week
                days_ahead += 7
            return (ref_date + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
            
    # Check 'on August 15', 'by July 30'
    for month_name, month_num in MONTHS.items():
        if month_name in text_lower:
            # Look for numbers near the month
            match = re.search(rf"{month_name}\s+(\d{{1,2}})|(\d{{1,2}})\s+{month_name}", text_lower)
            if match:
                day_num = int(match.group(1) or match.group(2))
                # Assume current or next year based on date
                year = ref_date.year
                if month_num < ref_date.month or (month_num == ref_date.month and day_num < ref_date.day):
                    year += 1
                try:
                    target_date = datetime(year, month_num, day_num)
                    return target_date.strftime("%Y-%m-%d")
                except ValueError:
                    pass
                    
    # Check standard ISO dates YYYY-MM-DD
    iso_match = re.search(r"(\d{4})-(\d{2})-(\d{2})", text)
    if iso_match:
        return iso_match.group(0)
        
    # Fallback to 7 days
    return (ref_date + timedelta(days=7)).strftime("%Y-%m-%d")

def extract_owner(text: str, speaker: str) -> str:
    """
    Extracts owner of a task. Checks if speaker claims task ('I will...', 'I'll...'),
    or assigns to someone else ('Rahul, can you...', 'Priya to do...').
    """
    text_lower = text.lower()
    
    # Speaker claims ownership
    if re.search(r"\b(i will|i'll|i can|i'm going to|i am going to|i've taken|i have taken)\b", text_lower):
        if speaker and speaker != "Unknown":
            return speaker
            
    # Checks assignments
    for name in TEAM_MEMBERS:
        if name.lower() in text_lower:
            # Check if name is associated with action verbs
            if re.search(rf"\b{name.lower()}\b.*?\b(will|can|should|to|complete|implement|handle)\b", text_lower) or \
               re.search(rf"\b(can|should|please|ask)\b.*?\b{name.lower()}\b", text_lower):
                return name
                
    # Fallback: if speaker is a team member, default to speaker
    if speaker in TEAM_MEMBERS:
        return speaker
        
    return TEAM_MEMBERS[0]  # absolute fallback

def classify_statement(text: str) -> tuple:
    """
    Classifies a statement into categories.
    Returns (category, confidence).
    """
    text_lower = text.lower()
    
    # Blocker Detection (High priority, since some overlap with risks)
    if any(k in text_lower for k in ["blocked on", "waiting for", "sandbox is failing", "cannot proceed", "blocker", "waiting approval", "dependency"]):
        return "Blocker", 0.92
        
    # Open Question Tracking
    if text.strip().endswith("?") or any(text_lower.startswith(q) for q in ["what ", "who ", "when ", "why ", "how ", "have we ", "are we ", "is there ", "do we "]):
        return "Question", 0.95
        
    # Action Item Extraction
    if any(k in text_lower for k in ["i will complete", "i will implement", "by Friday", "by July", "by August", "can you", "should launch", "will handle", "schedule a sync"]):
        return "Action Item", 0.94
        
    # Decision Intelligence
    if any(k in text_lower for k in ["decided to", "firm date", "official timeline", "we launch on", "launch on", "we should launch", "we decided", "launch date", "agreed to"]):
        return "Decision", 0.96
        
    # Risk Detection
    if any(k in text_lower for k in ["risk", "delay the release", "might delay", "budget risk", "schedule risk", "compliance risk", "security risk", "technical risk", "sandbox is constantly failing", "resource risk"]):
        return "Risk", 0.90
        
    # Suggestion / Requirement / Dependency
    if any(k in text_lower for k in ["suggest", "recommend", "should think about", "how about"]):
        return "Suggestion", 0.82
    if any(k in text_lower for k in ["require", "need to have", "must contain", "specs"]):
        return "Requirement", 0.85
    if any(k in text_lower for k in ["depends on", "dependency", "contingent on"]):
        return "Dependency", 0.88
        
    # General Discussion
    return "General", 0.80

def analyze_and_extract(statements: list, meeting_date: str = "2026-06-11") -> dict:
    """
    Processes a list of raw diarized statements and extracts Action Items,
    Decisions, Risks, Blockers, and Questions.
    """
    extracted_data = {
        "action_items": [],
        "decisions": [],
        "risks": [],
        "blockers": [],
        "questions": [],
        "parsed_statements": []
    }
    
    for stmt in statements:
        text = stmt["text"]
        speaker = stmt["speaker_name"]
        time_offset = stmt["start_time"]
        
        # Override classification if pre-baked transcript already had it
        cat, conf = classify_statement(text)
        if "category" in stmt:
            cat = stmt["category"]
            conf = 0.95
            
        stmt_entry = {
            "speaker_name": speaker,
            "text": text,
            "start_time": time_offset,
            "category": cat,
            "confidence": conf
        }
        extracted_data["parsed_statements"].append(stmt_entry)
        
        # Extract structured items based on classification
        if cat == "Action Item":
            owner = extract_owner(text, speaker)
            deadline = parse_deadline(text, meeting_date)
            
            # Determine Priority based on terms
            priority = "Medium"
            text_lower = text.lower()
            if any(k in text_lower for k in ["critical", "high priority", "urgent", "must", "blocker"]):
                priority = "High"
            elif any(k in text_lower for k in ["low priority", "nice to have", "someday"]):
                priority = "Low"
                
            extracted_data["action_items"].append({
                "description": text,
                "owner_name": owner,
                "deadline": deadline,
                "priority": priority,
                "dependencies": ""
            })
            
        elif cat == "Decision":
            # Determine decision maker
            maker = speaker if speaker and speaker != "Unknown" else "Team"
            
            importance = "Medium"
            if any(k in text.lower() for k in ["firm launch", "critical", "major", "official"]):
                importance = "High"
                
            extracted_data["decisions"].append({
                "description": text,
                "maker_name": maker,
                "timestamp": time_offset,
                "importance": importance
            })
            
        elif cat == "Risk":
            # Classify Risk Type
            text_lower = text.lower()
            risk_type = "Technical Risk"
            if "delay" in text_lower or "schedule" in text_lower or "timeline" in text_lower:
                risk_type = "Schedule Risk"
            elif "budget" in text_lower or "cost" in text_lower or "money" in text_lower:
                risk_type = "Budget Risk"
            elif "resource" in text_lower or "staffing" in text_lower or "team" in text_lower:
                risk_type = "Resource Risk"
            elif "security" in text_lower or "hack" in text_lower or "auth" in text_lower:
                risk_type = "Security Risk"
            elif "compliance" in text_lower or "gdpr" in text_lower or "audit" in text_lower:
                risk_type = "Compliance Risk"
                
            # Estimate Severity & Probability
            severity = "Medium"
            if "critical" in text_lower or "major" in text_lower or "catastrophic" in text_lower or "severe" in text_lower:
                severity = "High"
            elif "minor" in text_lower or "low" in text_lower:
                severity = "Low"
                
            prob = 50.0
            if "constantly" in text_lower or "75%" in text_lower or "high probability" in text_lower or "likely" in text_lower:
                prob = 75.0
            elif "might" in text_lower or "maybe" in text_lower or "possible" in text_lower:
                prob = 40.0
                
            extracted_data["risks"].append({
                "description": text,
                "risk_type": risk_type,
                "severity": severity,
                "probability": prob
            })
            
        elif cat == "Blocker":
            # Setup Blocker
            extracted_data["blockers"].append({
                "description": text,
                "age_days": 1,
                "status": "Active",
                "escalated": False,
                "date_added": meeting_date
            })
            
        elif cat == "Question":
            extracted_data["questions"].append({
                "text": text,
                "asked_by": speaker,
                "resolution_status": "Unresolved",
                "resolved_date": None
            })
            
    return extracted_data

def generate_meeting_summaries(meeting_title: str, extracted_data: dict) -> dict:
    """
    Compiles Executive, Detailed, and Short summaries using structured items.
    """
    action_list = "\n".join([f"- **{ai['owner_name']}**: {ai['description']} (Deadline: {ai['deadline']}, Priority: {ai['priority']})" for ai in extracted_data["action_items"]])
    decision_list = "\n".join([f"- {d['maker_name']} decided: {d['description']}" for d in extracted_data["decisions"]])
    risk_list = "\n".join([f"- [{r['risk_type']}] {r['description']} (Severity: {r['severity']}, Prob: {r['probability']}%)" for r in extracted_data["risks"]])
    blocker_list = "\n".join([f"- {b['description']} (Date Added: {b['date_added']})" for b in extracted_data["blockers"]])
    
    # Executive Summary (Brief, high-impact)
    executive = f"""# Executive Summary: {meeting_title}

## Overview
This meeting aligned the team on current deliverables and identified crucial project checkpoints. Key project milestones were debated, leading to finalized operational target dates.

## Strategic Decisions
{decision_list if decision_list else "- No critical decisions recorded."}

## High Severity Risks & Blockers
{blocker_list if blocker_list else ""}
{risk_list if risk_list else "- No high-level blockers or risks identified."}

## Immediate Priorities
{action_list if action_list else "- No immediate tasks assigned."}
"""

    # Detailed Summary (Complements the above with timelines and detailed lists)
    detailed = f"""# Detailed Sync Summary: {meeting_title}

## 1. Meeting Overview & Topics
The team convened to review milestones, assign action items, and address integration roadblocks. The discussion focused primarily on system components, release dates, and security measures.

## 2. Structured Decisions
{decision_list if decision_list else "- None"}

## 3. Comprehensive Action Items
{action_list if action_list else "- None"}

## 4. Active Risks & Escalated Obstacles
{risk_list if risk_list else "- No risks recorded"}

{blocker_list if blocker_list else "- No blockers recorded"}
"""

    # Short Summary (One-liner / paragraph style)
    short_items = []
    if extracted_data["decisions"]:
        short_items.append(f"Decisions made regarding: {', '.join([d['description'][:50] + '...' for d in extracted_data['decisions']])}.")
    if extracted_data["action_items"]:
        short_items.append(f"Tasks assigned to: {', '.join(set([ai['owner_name'] for ai in extracted_data['action_items']]))}.")
    if extracted_data["blockers"] or extracted_data["risks"]:
        short_items.append("Integration dependencies and release schedule risks were highlighted as immediate focus items.")
        
    short = f"**{meeting_title} Sync Summary:** " + " ".join(short_items)
    
    return {
        "short": short,
        "detailed": detailed,
        "executive": executive
    }
