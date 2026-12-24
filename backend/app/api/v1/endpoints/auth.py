import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, get_token_claims, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    RoleUpdateRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication & RBAC"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Employee user account",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    user = AuthService(db).register(payload)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse, summary="Authenticate and issue JWT")
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    return AuthService(db).authenticate(payload)


@router.post("/logout", response_model=MessageResponse, summary="Revoke current JWT token")
def logout(
    claims: dict = Depends(get_token_claims),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    _ = current_user
    AuthService(db).logout(claims)
    return MessageResponse(message="Successfully logged out and revoked access token.")


@router.get("/me", response_model=UserResponse, summary="Get authenticated user profile")
def read_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get(
    "/supervisor-check",
    response_model=MessageResponse,
    summary="Verify Manager, Administrator, or Owner operational access",
)
def supervisor_check(
    current_user: User = Depends(
        require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)
    ),
) -> MessageResponse:
    return MessageResponse(message=f"Authorized for floor supervision ({current_user.role.value}).")


@router.get(
    "/users",
    response_model=list[UserResponse],
    summary="List all user accounts (Owner & Administrator only)",
)
def list_users(
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR)),
    db: Session = Depends(get_db),
) -> list[UserResponse]:
    users = UserRepository(db).list_users()
    return [UserResponse.model_validate(u) for u in users]


@router.patch(
    "/users/{user_id}/role",
    response_model=UserResponse,
    summary="Assign RBAC role to a user (Owner & Administrator only)",
)
def update_user_role(
    user_id: uuid.UUID,
    payload: RoleUpdateRequest,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR)),
    db: Session = Depends(get_db),
) -> UserResponse:
    updated = AuthService(db).update_user_role(
        actor=actor,
        target_user_id=user_id,
        new_role=payload.role,
    )
    return UserResponse.model_validate(updated)
