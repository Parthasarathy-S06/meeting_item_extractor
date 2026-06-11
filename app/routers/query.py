from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import SearchQuery, SearchQueryResponse
from app.services.vector_store import vector_store

router = APIRouter(prefix="/api/search", tags=["search"])

@router.post("", response_model=SearchQueryResponse)
def query_organizational_memory(
    payload: SearchQuery,
    db: Session = Depends(get_db)
):
    """
    Performs a semantic query across the entire meeting knowledge base.
    Uses TF-IDF vector similarity and yields a synthesized summary (RAG).
    """
    # 1. Retrieve relevant statements from the index
    results = vector_store.search(
        db=db,
        query=payload.query,
        category_filter=payload.category_filter,
        top_k=6
    )
    
    # 2. Synthesize an answer from the retrieved items
    answer = vector_store.generate_rag_answer(
        query=payload.query,
        search_results=results
    )
    
    return {
        "query": payload.query,
        "answer": answer,
        "results": results
    }
