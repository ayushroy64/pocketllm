from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

# --- User Schemas ---

class UserBase(BaseModel):
    """Common attributes for a user."""
    username: str
    role: str = "user"

class UserCreate(UserBase):
    """Attributes required to create a new user (received from API)."""
    password: str

class User(UserBase):
    """Attributes returned by the API (sent to client)."""
    id: int
    
    class Config:
        # This tells Pydantic to read data from SQLAlchemy models
        orm_mode = True

# --- Authentication Schemas ---

class Token(BaseModel):
    """Attributes returned on successful login."""
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str
    role: str

class TokenData(BaseModel):
    """Attributes stored inside the JWT payload."""
    id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None


# --- Logging Schemas ---

class LogCreate(BaseModel):
    """Attributes required to create a log entry."""
    user_id: Optional[int] = None
    event_type: str
    metadata_json: Optional[str] = None

class Log(LogCreate):
    """Attributes returned when reading a log entry."""
    id: int
    timestamp: datetime
    
    class Config:
        orm_mode = True

# --- Chat Schemas ---

class MessageBase(BaseModel):
    role: str
    content: str

class Message(MessageBase):
    """Attributes returned for a single message."""
    id: int
    conversation_id: int
    created_at: datetime
    
    class Config:
        orm_mode = True

class MessageCreate(BaseModel):
    """Attributes required to send a new message."""
    conversation_id: Optional[int] = None # Null if it's a new chat
    content: str
    model_name: str = "llama2" # Default model to pull from Ollama
    

class ConversationBase(BaseModel):
    title: Optional[str] = "New Chat"

class Conversation(ConversationBase):
    """Attributes returned for a single conversation."""
    id: int
    user_id: int
    created_at: datetime
    
    class Config:
        orm_mode = True
        
class ConversationWithMessages(Conversation):
    """A full conversation with its message history."""
    messages: List[Message] = []
    
# --- Admin/Developer Schemas ---

class ApiKeyCreate(BaseModel):
    """Attributes required to create an API key (placeholder)."""
    pass # We might not need any, just a request to generate

class ApiKey(BaseModel):
    """Attributes returned after creating an API key."""
    id: int
    key_prefix: str
    is_active: bool
    created_at: datetime
    # Note: We will only return the full key *once* upon creation.
    
    class Config:
        orm_mode = True