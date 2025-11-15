import os
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from backend.db.database import init_db, get_db
# Import the routers
from backend.routers import auth_router, chat_router # <-- ADD chat_router

# --- INITIALIZATION ---

# Create the FastAPI app instance
app = FastAPI(
    title="PocketLLM API Gateway",
    description="Backend services for PocketLLM: Auth, Chat, Admin, and Telemetry.",
    version="1.0.0"
)

# 1. CORS Configuration
# Allow the frontend (running on http://localhost:3000) to communicate with the backend (8000)
origins = [
    "http://localhost",
    "http://localhost:3000",
    "http://localhost:8000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 2. Startup Event: Initialize Database
@app.on_event("startup")
def on_startup():
    """Initialize the SQLite database when the application starts."""
    print("Running startup event: Initializing SQLite database...")
    init_db()
    print("Database initialization complete.")


# --- CONTROLLERS / ROUTES ---

# Status Check Endpoint
@app.get("/api/status", tags=["System"])
def get_status(db: Session = Depends(get_db)):
    """Check the health of the API Gateway and the database connection."""
    try:
        db.execute("SELECT 1")
        db_status = "Connected"
    except Exception as e:
        db_status = f"Failed: {e}"
        return {
            "status": "online",
            "service": "PocketLLM Backend",
            "db_status": db_status,
            "error_detail": str(e)
        }
        
    return {
        "status": "online",
        "service": "PocketLLM Backend",
        "db_status": db_status
    }

# --- ROUTER INCLUDES ---
app.include_router(auth_router.router, prefix="/api/auth", tags=["Auth"])
app.include_router(chat_router.router, prefix="/api/chat", tags=["Chat"]) # <-- ADD THIS LINE
# app.include_router(admin_router, prefix="/api/admin", tags=["Admin"])
# app.include_router(dev_router, prefix="/api/developer", tags=["Developer"])