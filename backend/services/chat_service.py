from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload
from typing import List, Optional
from datetime import datetime
from backend.db.database import Conversation, Message, User
from backend.schemas import MessageCreate

# --- Conversation Functions ---

def get_conversations_by_user(db: Session, user_id: int) -> List[Conversation]:
    """Get all conversations for a specific user, most recent first."""
    return db.query(Conversation).filter(Conversation.user_id == user_id).order_by(Conversation.created_at.desc()).all()

def get_conversation_with_messages(db: Session, conversation_id: int, user_id: int) -> Optional[Conversation]:
    """Get a single conversation and all its messages, ensuring it belongs to the user."""
    return (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == user_id)
        .options(joinedload(Conversation.messages)) # Eager load messages
        .first()
    )

def get_or_create_conversation(db: Session, user_id: int, conversation_id: Optional[int] = None) -> Conversation:
    """
    Get a specific conversation if ID is provided and belongs to user,
    or create a new one if ID is None.
    """
    if conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id,
            Conversation.user_id == user_id
        ).first()
        if conversation:
            return conversation
    
    # If no conversation_id or conversation not found/not owned, create a new one
    new_conversation = Conversation(
        user_id=user_id,
        title="New Chat", # We can update this later
        created_at=datetime.utcnow()
    )
    db.add(new_conversation)
    db.commit()
    db.refresh(new_conversation)
    return new_conversation

# --- Message Functions ---

def add_message(db: Session, conversation_id: int, role: str, content: str) -> Message:
    """Add a new message (from user or model) to a conversation."""
    db_message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        created_at=datetime.utcnow()
    )
    db.add(db_message)
    db.commit()
    db.refresh(db_message)
    return db_message

def get_messages_for_ollama(db: Session, conversation_id: int) -> List[dict]:
    """
    Get all messages for a conversation, formatted as a list of dictionaries
    that the Ollama /api/chat endpoint expects.
    """
    db_messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).all()
    
    # Format for Ollama API
    return [{"role": msg.role, "content": msg.content} for msg in db_messages]