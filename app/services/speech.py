import os
import re
import json
import random

# A set of high-fidelity pre-baked diarized transcripts for demo audio files
DEMO_TRANSCRIPTS = {
    "engineering_sync": [
        {"speaker_name": "Rahul", "start_time": 10, "text": "Alright team, let's start the weekly sync. First, about the login API. I've encountered some issues with token refresh on OAuth, but I will complete the login API by Friday.", "confidence": 0.95, "category": "Action Item"},
        {"speaker_name": "Priya", "start_time": 45, "text": "Thanks Rahul. Let's make sure we have a backup strategy. We should launch the beta version on August 15, so login must be stable.", "confidence": 0.92, "category": "Decision"},
        {"speaker_name": "David", "start_time": 75, "text": "Priya, the payment gateway integration may delay the release. The third-party sandbox is constantly failing, which is a major schedule risk.", "confidence": 0.89, "category": "Risk"},
        {"speaker_name": "Priya", "start_time": 110, "text": "Okay. David, are we blocked on their support? Who can we escalate this to?", "confidence": 0.96, "category": "Question"},
        {"speaker_name": "David", "start_time": 130, "text": "Yes, we are waiting for approval on our sandbox upgrade request. I've submitted it twice, and it's a critical blocker for our subscription module.", "confidence": 0.91, "category": "Blocker"},
        {"speaker_name": "Rahul", "start_time": 160, "text": "I can help you review the API calls. I also have an open question: have we finalized the pricing model for the beta?", "confidence": 0.94, "category": "Question"},
        {"speaker_name": "Priya", "start_time": 185, "text": "No, we haven't finalized it. I will schedule a pricing sync with the product team tomorrow.", "confidence": 0.90, "category": "Action Item"},
        {"speaker_name": "David", "start_time": 215, "text": "Let's also make sure we document the security protocols. The compliance audit is coming up in September, which could be a resource risk if we fail it.", "confidence": 0.88, "category": "Risk"}
    ],
    "product_roadmap": [
        {"speaker_name": "Sarah", "start_time": 15, "text": "Welcome everyone. Let's align on the Q3 roadmap. First, we decided to launch on September 15. This is our firm launch date.", "confidence": 0.97, "category": "Decision"},
        {"speaker_name": "James", "start_time": 50, "text": "Wait Sarah, we just talked in the engineering sync, and we thought the launch was August 15. That is a clear decision conflict.", "confidence": 0.93, "category": "General"},
        {"speaker_name": "Sarah", "start_time": 78, "text": "Ah, we pushed it back to September 15 due to marketing readiness. Let's document this decision. The owner is Sarah.", "confidence": 0.91, "category": "Decision"},
        {"speaker_name": "Alex", "start_time": 115, "text": "Regarding database migrations, there's a compliance risk with GDPR guidelines on user data storage. We need to implement database encryption before beta.", "confidence": 0.88, "category": "Risk"},
        {"speaker_name": "James", "start_time": 140, "text": "Alex, can you take ownership of the database encryption task? The deadline is July 30.", "confidence": 0.95, "category": "Action Item"},
        {"speaker_name": "Alex", "start_time": 165, "text": "Yes, I will handle database encryption by July 30. But we have a third-party dependency: we need the AWS KMS access keys from DevOps.", "confidence": 0.92, "category": "Blocker"},
        {"speaker_name": "Sarah", "start_time": 200, "text": "Great. I will message DevOps to request KMS access keys for Alex today.", "confidence": 0.94, "category": "Action Item"}
    ]
}

def parse_transcript_text(text: str) -> list:
    """
    Parses Zoom, Google Meet, and plain text transcripts.
    Supported formats:
    - [00:01:20] Rahul: text
    - Rahul (00:01:20): text
    - Rahul: text
    - Rahul 00:01\ntext
    """
    segments = []
    lines = text.strip().split("\n")
    
    # Standard format regexes
    # Format 1: [00:01:20] Rahul: Text
    f1 = re.compile(r"^\[(\d{2}):(\d{2}):?(\d{2})?\]\s+([^:]+):\s*(.*)$")
    # Format 2: Rahul (00:01:20): Text
    f2 = re.compile(r"^([^\(]+)\s+\((\d{2}):(\d{2}):?(\d{2})?\):\s*(.*)$")
    # Format 3: Rahul: Text
    f3 = re.compile(r"^([^:]+):\s*(.*)$")
    
    current_time_offset = 0
    
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
            
        # Try matching Zoom style or Google Meet style
        # Format 4 (Google Meet style):
        # Rahul 10:15 AM
        # Text
        gmeet_match = re.match(r"^([^\d]+)\s+(\d{1,2}):(\d{2})\s*(AM|PM)?$", line)
        if gmeet_match and i + 1 < len(lines):
            speaker = gmeet_match.group(1).strip()
            # Simple conversion of time of day to simulated duration offset (increment by 30s)
            current_time_offset += 30
            text_content = lines[i+1].strip()
            segments.append({
                "speaker_name": speaker,
                "start_time": current_time_offset,
                "text": text_content,
                "confidence": 0.95
            })
            i += 2
            continue
            
        m1 = f1.match(line)
        if m1:
            h = int(m1.group(1))
            m = int(m1.group(2))
            s = int(m1.group(3)) if m1.group(3) else 0
            offset = h * 3600 + m * 60 + s
            speaker = m1.group(4).strip()
            content = m1.group(5).strip()
            segments.append({
                "speaker_name": speaker,
                "start_time": offset,
                "text": content,
                "confidence": 0.95
            })
            i += 1
            continue
            
        m2 = f2.match(line)
        if m2:
            speaker = m2.group(1).strip()
            h = int(m2.group(2))
            m = int(m2.group(3))
            s = int(m2.group(4)) if m2.group(4) else 0
            offset = h * 3600 + m * 60 + s
            content = m2.group(5).strip()
            segments.append({
                "speaker_name": speaker,
                "start_time": offset,
                "text": content,
                "confidence": 0.95
            })
            i += 1
            continue
            
        m3 = f3.match(line)
        if m3:
            speaker = m3.group(1).strip()
            content = m3.group(2).strip()
            current_time_offset += 15  # increment time by 15s per statement
            segments.append({
                "speaker_name": speaker,
                "start_time": current_time_offset,
                "text": content,
                "confidence": 0.95
            })
            i += 1
            continue
            
        # Raw text line (append to previous speaker if possible)
        if segments:
            segments[-1]["text"] += " " + line
        else:
            # First line has no speaker label
            segments.append({
                "speaker_name": "Unknown",
                "start_time": 0,
                "text": line,
                "confidence": 0.70
            })
        i += 1
        
    return segments

def generate_mock_audio_transcript(filename: str) -> list:
    """
    Simulates speech-to-text diarization for uploaded audio/video files.
    Checks for known names or generates a random high-quality meeting conversation.
    """
    # Clean filename to see if it matches our pre-baked ones
    clean_name = os.path.splitext(os.path.basename(filename).lower())[0]
    
    for key in DEMO_TRANSCRIPTS:
        if key in clean_name:
            return DEMO_TRANSCRIPTS[key]
            
    # If not a recognized file, generate a random realistic meeting script
    speakers = ["Rahul", "Priya", "David", "Sarah", "Alex", "James"]
    selected_speakers = random.sample(speakers, k=4)
    
    topics = [
        "auth integration", "performance dashboard", "database encryption",
        "CI/CD pipeline stabilization", "frontend styling review", "mobile app beta"
    ]
    topic = random.choice(topics)
    
    transcript = [
        {
            "speaker_name": selected_speakers[0],
            "start_time": 12,
            "text": f"Thanks for hopping on. Today, we need to discuss our progress on the {topic}.",
            "confidence": 0.94
        },
        {
            "speaker_name": selected_speakers[1],
            "start_time": 35,
            "text": f"I have been working on that. I will complete the {topic} implementation by next Friday.",
            "confidence": 0.96
        },
        {
            "speaker_name": selected_speakers[2],
            "start_time": 68,
            "text": f"Wait, the third-party dependencies are not ready yet. This is a severe compliance risk for the {topic} release.",
            "confidence": 0.88
        },
        {
            "speaker_name": selected_speakers[3],
            "start_time": 95,
            "text": f"Let's make sure we launch the beta version on August 20. That is our official timeline.",
            "confidence": 0.93
        },
        {
            "speaker_name": selected_speakers[1],
            "start_time": 125,
            "text": "I am currently blocked on DevOps for AWS sandbox clearance. I've been waiting for approval for three days.",
            "confidence": 0.91
        },
        {
            "speaker_name": selected_speakers[0],
            "start_time": 155,
            "text": "Have we finalized the client requirements? I will coordinate with the product manager tomorrow.",
            "confidence": 0.95
        }
    ]
    
    return transcript
