from datetime import datetime, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse


class AuthService:
    """Business logic for user registration, login, logout, and role changes."""

    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def register(self, payload: RegisterRequest) -> User:
        existing = self.repo.get_by_email(payload.email)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        hashed = hash_password(payload.password)
        # Public registration always starts at least-privilege Employee role.
        return self.repo.create_user(
            email=payload.email,
            full_name=payload.full_name,
            hashed_password=hashed,
            role=UserRole.EMPLOYEE,
        )

    def authenticate(self, payload: LoginRequest) -> TokenResponse:
        user = self.repo.get_by_email(payload.email)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated.",
            )
        token, _, _ = create_access_token(
            subject=str(user.id),
            role=user.role.value,
            email=user.email,
        )
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            user=UserResponse.model_validate(user),
        )

    def logout(self, token_claims: dict) -> None:
        jti = token_claims["jti"]
        exp_ts = token_claims["exp"]
        expires_at = datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        self.repo.revoke_token(jti=jti, expires_at=expires_at)

    def update_user_role(
        self,
        actor: User,
        target_user_id: uuid.UUID,
        new_role: UserRole,
    ) -> User:
        target = self.repo.get_by_id(target_user_id)
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target user not found.",
            )
        if new_role == UserRole.OWNER and actor.role != UserRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an Owner can assign the Owner role.",
            )
        if target.role == UserRole.OWNER and actor.role != UserRole.OWNER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only an Owner can modify another Owner account.",
            )
        return self.repo.update_role(target, new_role)
