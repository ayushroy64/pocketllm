from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta
from backend.db.database import get_db, User
from backend.schemas import UserCreate, User as UserSchema, Token
from backend.services import user_service, auth_service, logging_service

router = APIRouter()

# --- Public Endpoints: Registration and Login ---

@router.post("/register", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    Creates a new user account.
    """
    db_user = user_service.get_user_by_username(db, username=user_in.username)
    if db_user:
        logging_service.log_event(db, "REGISTER_FAILED", metadata={"reason": "Username already exists", "username": user_in.username})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already registered")
    
    new_user = user_service.create_user(db, user=user_in)
    
    logging_service.log_event(db, "REGISTER_SUCCESS", user_id=new_user.id)
    
    return new_user


@router.post("/login", response_model=Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Authenticates a user and returns a JWT access token.
    Uses form data, not JSON.
    """
    username = form_data.username
    password = form_data.password
    
    user = user_service.get_user_by_username(db, username=username)
    if not user or not user_service.verify_password(password, user.hashed_password):
        logging_service.log_event(db, "LOGIN_FAILED", metadata={"reason": "Incorrect credentials", "username": username})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token_expires = timedelta(minutes=auth_service.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth_service.create_access_token(
        data={"sub": user.id, "username": user.username, "role": user.role},
        expires_delta=access_token_expires
    )
    
    logging_service.log_event(db, "LOGIN_SUCCESS", user_id=user.id)
    
    return Token(
        access_token=access_token,
        user_id=user.id,
        username=user.username,
        role=user.role
    )

@router.get("/me", response_model=UserSchema)
def read_users_me(current_user: User = Depends(auth_service.get_current_user)):
    """
    Retrieves details about the currently authenticated user.
    This is a protected endpoint.
    """
    return current_user