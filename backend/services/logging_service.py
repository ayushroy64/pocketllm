import json
from sqlalchemy.orm import Session
from datetime import datetime
from backend.db.database import Log
from typing import Optional

def log_event(
    db: Session, 
    event_type: str, 
    user_id: Optional[int] = None, 
    metadata: Optional[dict] = None
):
    """
    Logs an event to the SQLite database.
    
    :param db: The SQLAlchemy database session.
    :param event_type: A string describing the event (e.g., 'LOGIN_SUCCESS', 'PROMPT_SENT').
    :param user_id: The ID of the user performing the action (optional for system events).
    :param metadata: Optional dictionary of extra details (e.g., {'tokens': 400}).
    """
    
    try:
        # Convert the metadata dictionary to a JSON string if it exists
        metadata_str = json.dumps(metadata) if metadata else None
        
        db_log = Log(
            user_id=user_id,
            timestamp=datetime.utcnow(),
            event_type=event_type,
            metadata_json=metadata_str
        )
        
        db.add(db_log)
        db.commit()
        # db.refresh(db_log) # Refresh is not necessary for fire-and-forget logging
        
    except Exception as e:
        # Crucially, we print the error but do NOT raise an exception, 
        # as logging should not block the primary operation.
        print(f"Error during logging event '{event_type}': {e}")
        db.rollback() # Rollback the session if the log commit failed