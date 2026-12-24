from datetime import datetime
from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import RevokedToken, User, UserRole


class UserRepository:
    """Data-access layer for user accounts and JWT revocation tracking."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email.lower().strip())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        return self.db.get(User, user_id)

    def list_users(self) -> list[User]:
        stmt = select(User).order_by(User.created_at.desc())
        return list(self.db.execute(stmt).scalars().all())

    def create_user(
        self,
        email: str,
        full_name: str,
        hashed_password: str,
        role: UserRole = UserRole.EMPLOYEE,
    ) -> User:
        user = User(
            email=email.lower().strip(),
            full_name=full_name.strip(),
            hashed_password=hashed_password,
            role=role,
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_role(self, user: User, role: UserRole) -> User:
        user.role = role
        self.db.commit()
        self.db.refresh(user)
        return user

    def is_token_revoked(self, jti: str) -> bool:
        stmt = select(RevokedToken.id).where(RevokedToken.jti == jti)
        return self.db.execute(stmt).scalar_one_or_none() is not None

    def revoke_token(self, jti: str, expires_at: datetime) -> None:
        if self.is_token_revoked(jti):
            return
        entry = RevokedToken(jti=jti, expires_at=expires_at)
        self.db.add(entry)
        self.db.commit()
