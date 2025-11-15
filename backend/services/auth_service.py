from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from fastapi import Depends, status, HTTPException
from fastapi.security import OAuth2PasswordBearer
from backend.db.database import User, get_db
from backend.schemas import TokenData
from sqlalchemy.orm import Session
from backend.services import user_service

# --- Configuration (Hardcoded for simplicity, usually from environment variables) ---
SECRET_KEY = "SUPER_SECRET_POCKETLLM_KEY_DO_NOT_SHARE" # Replace this in production
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 300 # 5 hours

# OAuth2 scheme for dependency injection
# This tells FastAPI that the token will be sent in the header
# and provides a URL for the /docs page to use for its "Authorize" button.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """Generates a JWT token containing user ID and role."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    # "sub" is the standard claim for the subject (user ID)
    to_encode.update({"exp": expire.timestamp()})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[TokenData]:
    """Decodes a JWT token and returns the payload data."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        
        # We enforce the presence of essential claims
        id: int = payload.get("sub")
        username: str = payload.get("username")
        role: str = payload.get("role")
        
        if id is None or username is None or role is None:
            return None
            
        return TokenData(id=int(id), username=username, role=role)
        
    except JWTError:
        return None # Token is invalid or expired

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """Dependency function to get the currently authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    token_data = decode_access_token(token)
    if token_data is None:
        raise credentials_exception
        
    user = user_service.get_user_by_id(db, user_id=token_data.id)
    
    if user is None:
        raise credentials_exception
        
    return user
    
def get_current_admin(current_user: User = Depends(get_current_user)):
    """Dependency function to restrict access to Admin role."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource. Admin role required."
        )
    return current_user

def get_current_developer(current_user: User = Depends(get_current_user)):
    """Dependency function to restrict access to Developer or Admin role."""
    if current_user.role not in ["developer", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this resource. Developer or Admin role required."
        )
    return current_user