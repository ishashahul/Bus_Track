"""
Auth router — JWT login, registration, token refresh.
"""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.gateway.core.dependencies import get_db
from backend.gateway.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from backend.gateway.schemas.user import (
    TokenRefresh,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Register a new user."""
    # Check if email already exists
    result = await db.execute(
        text("SELECT id FROM users WHERE email = :email"),
        {"email": user_data.email},
    )
    if result.fetchone():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Insert new user
    hashed = hash_password(user_data.password)
    result = await db.execute(
        text(
            "INSERT INTO users (email, hashed_password, role, full_name) "
            "VALUES (:email, :hashed_password, :role, :full_name) "
            "RETURNING id, email, full_name, role, is_active, created_at"
        ),
        {
            "email": user_data.email,
            "hashed_password": hashed,
            "role": user_data.role,
            "full_name": user_data.full_name,
        },
    )
    row = result.fetchone()
    return UserResponse(
        id=row[0],
        email=row[1],
        full_name=row[2],
        role=row[3],
        is_active=row[4],
        created_at=row[5],
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Authenticate and return JWT tokens."""
    result = await db.execute(
        text("SELECT id, email, hashed_password, role FROM users WHERE email = :email"),
        {"email": credentials.email},
    )
    row = result.fetchone()

    if not row or not verify_password(credentials.password, row[2]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token_data = {"sub": str(row[0]), "email": row[1], "role": row[3]}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(body: TokenRefresh):
    """Refresh an expired access token using a valid refresh token."""
    payload = decode_token(body.refresh_token)
    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    token_data = {"sub": payload["sub"], "email": payload["email"], "role": payload["role"]}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
    )
