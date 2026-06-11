from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import KnowledgeGraphResponse
from app.services.graph import build_knowledge_graph

router = APIRouter(prefix="/api/graph", tags=["graph"])

@router.get("", response_model=KnowledgeGraphResponse)
def get_graph_data(db: Session = Depends(get_db)):
    """
    Retrieves the complete node-link knowledge graph representing
    the relationships inside the organization.
    """
    return build_knowledge_graph(db)
