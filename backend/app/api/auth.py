import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from app.core.config import settings

from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin, UserResponse, Token, GoogleAuthPayload
from app.core.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Authentication"])
logger = logging.getLogger(__name__)


def resolve_user_role(email: str) -> str:
    """Return 'admin' if the email matches ADMIN_EMAIL in .env, otherwise 'customer'.

    Only call this for an email whose ownership is proven (verified Google sign-in).
    """
    admin_email = settings.ADMIN_EMAIL.strip().lower()
    if admin_email and email.strip().lower() == admin_email:
        return "admin"
    return "customer"


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists."
        )

    # Hash the password and save to database.
    # Password signup does not prove email ownership, so it never grants admin.
    new_user = User(
        email=user.email,
        hashed_password=hash_password(user.password),
        role="customer",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


@router.post("/login", response_model=Token)
#using OAuth2 Standard for login with form data
# def login(
#     form_data: OAuth2PasswordRequestForm = Depends(),
#     db: Session = Depends(get_db)
# ):
#using pydentic JSON body instead of form data for login
def login(login_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == login_data.email).first()

    # Check user existence and verify password hash (guarding Google-only users without a password)
    if not user or not user.hashed_password or not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Mint access token with safe identifier and role claims
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id, "role": user.role}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "email": user.email,
        "role": user.role,
    }


@router.post("/google", response_model=Token)
def google_auth(payload: GoogleAuthPayload, db: Session = Depends(get_db)):
    try:
        id_info = id_token.verify_oauth2_token(
            payload.credential,
            google_requests.Request(),
            settings.GOOGLE_CLIENT_ID
        )
    except ValueError as exc:
        logger.warning("Google ID token verification failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google credential token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # 1. Enforce verified email status from Google
    if not id_info.get("email_verified"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account email is not verified"
        )

    email = id_info.get("email")
    google_sub = id_info.get("sub") # Unique, unchanging Google identifier
    expected_role = resolve_user_role(email)

    # 2. Check if a user exists with this email
    user = db.query(User).filter(User.email == email).first()

    if user:
        # Case A: User already exists. Link Google ID or promote to admin if matching ADMIN_EMAIL
        updated = False
        # Someone else may have registered the admin email with their own password,
        # so drop that password before this account is first linked or promoted
        if expected_role == "admin" and (not user.google_id or user.role != "admin"):
            user.hashed_password = None
            user.role = "admin"
            updated = True
        if not user.google_id:
            user.google_id = google_sub
            updated = True
        if updated:
            db.commit()
            db.refresh(user)
    else:
        # Case B: Completely new user registering directly via Google
        user = User(
            email=email,
            google_id=google_sub,
            hashed_password=None,
            role=expected_role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    # 3. Issue internal JWT
    access_token = create_access_token(
        data={"sub": user.email, "user_id": user.id, "role": user.role}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "email": user.email,
        "role": user.role,
    }