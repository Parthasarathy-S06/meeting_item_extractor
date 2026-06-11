from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from app.config import STATIC_DIR
from app.database import engine, Base, SessionLocal
from app.seed import seed_database
from app.services.vector_store import vector_store
from app.routers import meetings, tasks, decisions, analytics, query, graph

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    Base.metadata.create_all(bind=engine)
    
    # Auto-seed if database is empty
    db = SessionLocal()
    try:
        from app.models import Meeting
        if db.query(Meeting).count() == 0:
            print("No meetings found in DB. Auto-seeding...")
            seed_database()
        # Pre-build vector store index
        print("Building local semantic search indexes...")
        vector_store.build_index(db)
    except Exception as e:
        print(f"Error during startup seeding/indexing: {e}")
    finally:
        db.close()
        
    yield
    # Shutdown logic (if any)

app = FastAPI(
    title="Meeting Intelligence Platform",
    description="Transforms corporate meetings into structured organizational intelligence.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for local development integrations
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(meetings.router)
app.include_router(tasks.router)
app.include_router(decisions.router)
app.include_router(analytics.router)
app.include_router(query.router)
app.include_router(graph.router)

# Mount the static directory to serve the SPA frontend
if os.path.exists(STATIC_DIR):
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    print(f"Warning: Static directory '{STATIC_DIR}' does not exist yet. Create it to serve the UI.")
