from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.models.user import UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import LoginRequest, TokenResponse, UserResponse

ALLOWED_LOGIN_ROLES = {UserRole.OWNER, UserRole.MANAGER}


class AuthService:
    """Authentication business logic restricted to Manager and Owner accounts."""

    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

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
        if user.role not in ALLOWED_LOGIN_ROLES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Manager and Owner accounts can sign in.",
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
