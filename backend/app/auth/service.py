"""
Authentication service.
"""
from typing import Optional
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User
from app.models.refresh_token import RefreshToken
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_token_type
)
from app.core.exceptions import UnauthorizedError, ConflictError, NotFoundError
from app.auth.schemas import LoginRequest, RegisterRequest, Token


class AuthService:
    """Service for authentication operations."""
    
    @staticmethod
    async def register(
        db: AsyncSession,
        register_data: RegisterRequest
    ) -> User:
        """
        Register a new user.
        
        Args:
            db: Database session
            register_data: Registration data
            
        Returns:
            Created user
            
        Raises:
            ConflictError: If email already exists
        """
        # Check if user already exists
        result = await db.execute(
            select(User).where(User.email == register_data.email, User.deleted_at.is_(None))
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise ConflictError(f"User with email '{register_data.email}' already exists")
        
        # Create new user
        password_hash = hash_password(register_data.password)
        
        user = User(
            email=register_data.email,
            password_hash=password_hash,
            first_name=register_data.first_name,
            last_name=register_data.last_name,
            role=register_data.role,
            phone=register_data.phone,
            date_of_birth=datetime.fromisoformat(register_data.date_of_birth).date() if register_data.date_of_birth else None,
            is_active=True
        )
        
        db.add(user)
        await db.flush()
        await db.refresh(user)
        
        return user
    
    @staticmethod
    async def login(
        db: AsyncSession,
        login_data: LoginRequest
    ) -> Token:
        """
        Authenticate user and return tokens.
        
        Args:
            db: Database session
            login_data: Login credentials
            
        Returns:
            Access and refresh tokens
            
        Raises:
            UnauthorizedError: If credentials are invalid
        """
        # Get user by email
        result = await db.execute(
            select(User).where(
                User.email == login_data.email,
                User.deleted_at.is_(None)
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise UnauthorizedError("Invalid email or password")
        
        # Verify password
        if not verify_password(login_data.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        
        # Check if user is active
        if not user.is_active:
            raise UnauthorizedError("User account is inactive")
        
        # Create tokens
        token_data = {"sub": str(user.user_id), "role": user.role}
        access_token = create_access_token(token_data)
        refresh_token_str = create_refresh_token(token_data)
        
        # Hash and store refresh token
        from app.core.security import hash_password as hash_token
        refresh_token_hash = hash_token(refresh_token_str)
        
        refresh_token = RefreshToken(
            user_id=user.user_id,
            token_hash=refresh_token_hash,
            expires_at=datetime.utcnow() + timedelta(days=7)  # From config
        )
        
        db.add(refresh_token)
        await db.commit()
        
        return Token(
            access_token=access_token,
            refresh_token=refresh_token_str,
            token_type="bearer"
        )
    
    @staticmethod
    async def refresh_access_token(
        db: AsyncSession,
        refresh_token_str: str
    ) -> Token:
        """
        Refresh access token using refresh token.
        
        Args:
            db: Database session
            refresh_token_str: Refresh token string
            
        Returns:
            New access and refresh tokens
            
        Raises:
            UnauthorizedError: If refresh token is invalid
        """
        try:
            payload = decode_token(refresh_token_str)
            
            # Verify token type
            if not verify_token_type(payload, "refresh"):
                raise UnauthorizedError("Invalid token type")
            
            user_id = UUID(payload.get("sub"))
            
        except (ValueError, KeyError) as e:
            raise UnauthorizedError(f"Invalid refresh token: {str(e)}")
        
        # Get user
        result = await db.execute(select(User).where(User.user_id == user_id))
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise UnauthorizedError("User not found or inactive")
        
        # Verify refresh token exists and is not revoked
        from app.core.security import verify_password as verify_token
        from sqlalchemy import func
        
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > func.now()
            )
        )
        stored_tokens = result.scalars().all()
        
        # Try to match token hash
        token_found = False
        for stored_token in stored_tokens:
            if verify_token(refresh_token_str, stored_token.token_hash):
                token_found = True
                # Revoke old token
                stored_token.revoked_at = datetime.utcnow()
                break
        
        if not token_found:
            raise UnauthorizedError("Invalid or expired refresh token")
        
        # Create new tokens
        token_data = {"sub": str(user.user_id), "role": user.role}
        access_token = create_access_token(token_data)
        new_refresh_token_str = create_refresh_token(token_data)
        
        # Store new refresh token
        from app.core.security import hash_password as hash_token
        refresh_token_hash = hash_token(new_refresh_token_str)
        
        new_refresh_token = RefreshToken(
            user_id=user.user_id,
            token_hash=refresh_token_hash,
            expires_at=datetime.utcnow() + timedelta(days=7)
        )
        
        db.add(new_refresh_token)
        await db.commit()
        
        return Token(
            access_token=access_token,
            refresh_token=new_refresh_token_str,
            token_type="bearer"
        )
    
    @staticmethod
    async def logout(
        db: AsyncSession,
        refresh_token_str: str,
        user_id: UUID
    ) -> None:
        """
        Revoke refresh token (logout).
        
        Args:
            db: Database session
            refresh_token_str: Refresh token to revoke
            user_id: User ID
        """
        from app.core.security import verify_password as verify_token
        
        result = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None)
            )
        )
        stored_tokens = result.scalars().all()
        
        # Revoke matching token
        for stored_token in stored_tokens:
            if verify_token(refresh_token_str, stored_token.token_hash):
                stored_token.revoked_at = datetime.utcnow()
                await db.commit()
                return
        
        # If token not found, silently succeed (idempotent)

