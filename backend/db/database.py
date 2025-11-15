from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import sessionmaker, relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from typing import Optional

# 1. Define the database URL
# This will create a file named 'pocketllm.db' in the 'backend' folder.
DATABASE_URL = "sqlite:///./pocketllm.db"

# 2. Create the SQLAlchemy engine
# connect_args is necessary for SQLite to allow it to be used by
# multiple threads, which FastAPI does.
engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)

# 3. Create a configured "Session" class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 4. Create a Base class for our models to inherit from
Base = declarative_base()

# --- 5. Define Database Models (Tables) ---

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="user", nullable=False) # Roles: 'user', 'developer', 'admin'
    
    # Relationships: A user can have many conversations, logs, and API keys
    conversations = relationship("Conversation", back_populates="owner")
    logs = relationship("Log", back_populates="user")
    api_keys = relationship("ApiKey", back_populates="owner")

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String, default="New Chat")
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships: A conversation belongs to one user and has many messages
    owner = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False) # 'user' or 'model'
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships: A message belongs to one conversation
    conversation = relationship("Conversation", back_populates="messages")

class Log(Base):
    __tablename__ = "logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Null for system events
    timestamp = Column(DateTime, default=datetime.utcnow)
    event_type = Column(String, nullable=False) # e.g., 'LOGIN_SUCCESS', 'PROMPT_SENT'
    metadata_json = Column(Text, nullable=True) # Store extra info as a JSON string
    
    # Relationships: A log event can be linked to a user
    user = relationship("User", back_populates="logs")

class ApiKey(Base):
    __tablename__ = "api_keys"
    id = Column(Integer, primary_key=True, index=True)
    key_hash = Column(String, unique=True, nullable=False) # Store a hash of the API key
    key_prefix = Column(String, unique=True, nullable=False) # A short prefix to identify the key (e.g., "pl_...")
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships: An API key belongs to one user
    owner = relationship("User", back_populates="api_keys")

# --- 6. Helper Functions ---

def init_db():
    """
    Creates all tables in the database.
    This is called by `main.py` on startup.
    """
    Base.metadata.create_all(bind=engine)

def get_db():
    """
    FastAPI Dependency to get a DB session.
    Yields a session for one request and closes it after.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 7. Main block to allow running this file directly
if __name__ == "__main__":
    """
    This allows you to create the database file and tables manually
    by running `python backend/db/database.py` from your root directory.
    This is the step mentioned in the README.md.
    """
    print("Initializing SQLite database structure...")
    init_db()
    print("Database initialization complete. 'pocketllm.db' file created.")