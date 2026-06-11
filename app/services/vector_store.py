import numpy as np
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sqlalchemy.orm import Session
from app.models import Statement, Meeting

class LocalVectorStore:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words='english', lowercase=True)
        self.statements = []
        self.vectors = None
        self.is_fitted = False

    def build_index(self, db: Session):
        """
        Loads all statements from the database and fits the TF-IDF index.
        """
        # Fetch statements along with their meeting titles
        results = db.query(Statement, Meeting.title).join(
            Meeting, Statement.meeting_id == Meeting.id
        ).all()
        
        if not results:
            self.statements = []
            self.vectors = None
            self.is_fitted = False
            return
            
        self.statements = []
        texts = []
        
        for stmt, title in results:
            self.statements.append({
                "id": stmt.id,
                "meeting_id": stmt.meeting_id,
                "meeting_title": title,
                "speaker_name": stmt.speaker_name,
                "text": stmt.text,
                "start_time": stmt.start_time,
                "category": stmt.category
            })
            texts.append(f"{stmt.speaker_name}: {stmt.text}")
            
        if texts:
            try:
                self.vectors = self.vectorizer.fit_transform(texts).toarray()
                self.is_fitted = True
            except ValueError:
                # Occurs if vectorizer only sees stop words
                self.is_fitted = False

    def search(self, db: Session, query: str, category_filter: str = None, top_k: int = 5) -> list:
        """
        Executes a TF-IDF cosine-similarity search against the loaded index.
        """
        # Proactively rebuild index to capture new statements
        self.build_index(db)
        
        if not self.is_fitted or not self.statements:
            return []
            
        try:
            query_vector = self.vectorizer.transform([query]).toarray()[0]
        except Exception:
            return []
            
        # Compute cosine similarity
        query_norm = np.linalg.norm(query_vector)
        if query_norm == 0:
            # Fallback to keyword matching
            similarities = np.zeros(len(self.statements))
            words = re.findall(r'\w+', query.lower())
            for idx, stmt in enumerate(self.statements):
                matches = sum(1 for w in words if w in stmt["text"].lower())
                similarities[idx] = matches / len(words) if words else 0
        else:
            similarities = []
            for vec in self.vectors:
                vec_norm = np.linalg.norm(vec)
                if vec_norm == 0:
                    similarities.append(0.0)
                else:
                    sim = np.dot(query_vector, vec) / (query_norm * vec_norm)
                    similarities.append(float(sim))
            similarities = np.array(similarities)
            
        # Apply category filter if requested
        if category_filter:
            for idx, stmt in enumerate(self.statements):
                if stmt["category"] != category_filter:
                    similarities[idx] = -1.0
                    
        # Sort and get top_k
        top_indices = np.argsort(similarities)[::-1]
        
        results = []
        for idx in top_indices:
            if len(results) >= top_k:
                break
            score = similarities[idx]
            if score <= 0.0:  # Skip irrelevant matches
                continue
                
            stmt = self.statements[idx]
            results.append({
                "score": score,
                "category": stmt["category"],
                "text": stmt["text"],
                "speaker": stmt["speaker_name"],
                "meeting_id": stmt["meeting_id"],
                "meeting_title": stmt["meeting_title"],
                "timestamp": stmt["start_time"]
            })
            
        # Fallback keyword match check if cosine similarities yield empty results
        if not results:
            words = re.findall(r'\w+', query.lower())
            fallback_results = []
            for stmt in self.statements:
                if category_filter and stmt["category"] != category_filter:
                    continue
                matches = sum(1 for w in words if w in stmt["text"].lower())
                if matches > 0:
                    fallback_results.append((matches / len(words), stmt))
            fallback_results.sort(key=lambda x: x[0], reverse=True)
            for score, stmt in fallback_results[:top_k]:
                results.append({
                    "score": score * 0.5, # give lower score weight for fallback
                    "category": stmt["category"],
                    "text": stmt["text"],
                    "speaker": stmt["speaker_name"],
                    "meeting_id": stmt["meeting_id"],
                    "meeting_title": stmt["meeting_title"],
                    "timestamp": stmt["start_time"]
                })
                
        return results

    def generate_rag_answer(self, query: str, search_results: list) -> str:
        """
        Stitches together an intelligent answer based on the retrieved context results.
        """
        if not search_results:
            return "I couldn't find any information in the organizational memory relating to your query."
            
        # Group by category to formulate structured response
        decisions = [r for r in search_results if r["category"] == "Decision"]
        tasks = [r for r in search_results if r["category"] == "Action Item"]
        risks = [r for r in search_results if r["category"] == "Risk"]
        blockers = [r for r in search_results if r["category"] == "Blocker"]
        
        summary_parts = []
        
        # Parse query intent
        query_lower = query.lower()
        
        if "decision" in query_lower or "pricing" in query_lower or "launch" in query_lower:
            if decisions:
                summary_parts.append("Based on the recorded organizational memory, the following decisions were finalized:")
                for d in decisions:
                    summary_parts.append(f"- During the '{d['meeting_title']}' sync, {d['speaker']} confirmed: \"{d['text']}\"")
            elif search_results:
                # use top match as decision fallback
                top = search_results[0]
                summary_parts.append(f"Regarding your query, in the '{top['meeting_title']}' meeting, {top['speaker']} discussed: \"{top['text']}\"")
                
        elif "who" in query_lower or "owner" in query_lower or "auth" in query_lower or "login" in query_lower or "task" in query_lower:
            if tasks:
                summary_parts.append("According to meeting action items, here is task ownership details:")
                for t in tasks:
                    summary_parts.append(f"- **{t['speaker']}** agreed to own the task: \"{t['text']}\" (discussed in '{t['meeting_title']}')")
            elif search_results:
                top = search_results[0]
                summary_parts.append(f"Regarding ownership, the most relevant segment is from the '{top['meeting_title']}' meeting where {top['speaker']} mentioned: \"{top['text']}\"")
                
        elif "risk" in query_lower or "blocker" in query_lower or "delay" in query_lower or "sandbox" in query_lower:
            if risks or blockers:
                summary_parts.append("The organizational memory has recorded several project roadblocks and risks:")
                for r in risks:
                    summary_parts.append(f"- **{r['speaker']}** identified a risk in '{r['meeting_title']}': \"{r['text']}\"")
                for b in blockers:
                    summary_parts.append(f"- In '{b['meeting_title']}', {b['speaker']} highlighted a blocker: \"{b['text']}\"")
            elif search_results:
                top = search_results[0]
                summary_parts.append(f"Regarding project risk/blockers, in the '{top['meeting_title']}' meeting, {top['speaker']} raised: \"{top['text']}\"")
                
        else:
            # Generic response synthesizer
            summary_parts.append("Here is the relevant information retrieved from the organizational knowledge base:")
            for r in search_results[:3]:
                summary_parts.append(f"- **[{r['category']}]** In the '{r['meeting_title']}' sync, {r['speaker']} stated: \"{r['text']}\"")
                
        return "\n".join(summary_parts)

# Singleton vector store instance
vector_store = LocalVectorStore()
