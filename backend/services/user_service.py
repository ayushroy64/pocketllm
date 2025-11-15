from sqlalchemy.orm import Session
from passlib.context import CryptContext
from backend.db.database import User
from backend.schemas import UserCreate
from typing import List, Optional

# Setup password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password, hashed_password):
    """Check if the plain password matches the hashed password."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    """Generate a hash for the given password."""
    return pwd_context.hash(password)

def get_user_by_username(db: Session, username: str) -> Optional[User]:
    """Retrieve a user by their unique username."""
    return db.query(User).filter(User.username == username).first()

def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Retrieve a user by their ID."""
    return db.query(User).filter(User.id == user_id).first()

def create_user(db: Session, user: UserCreate) -> User:
    """Create a new user and hash the password before saving."""
    hashed_password = get_password_hash(user.password)
    db_user = User(
        username=user.username,
        hashed_password=hashed_password,
        role=user.role 
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user
    
def get_users(db: Session, skip: int = 0, limit: int = 100) -> List[User]:
    """Retrieve a list of all users."""
    return db.query(User).offset(skip).limit(limit).all()

def update_user_role(db: Session, user_id: int, new_role: str) -> Optional[User]:
    """Update a user's role (Admin functionality)."""
    db_user = get_user_by_id(db, user_id)
    if db_user:
        db_user.role = new_role
        db.commit()
        db.refresh(db_user)
        return db_user
    return None