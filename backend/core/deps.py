
from dataclasses import dataclass

from fastapi import Cookie, Depends, Header, HTTPException
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from backend.core.config import settings
from backend.core.database import get_db_session
from backend.models.models import (
    Organization,
    OrganizationMember,
    User,
)


VALID_ORGANIZATION_ROLES = {
    "owner",
    "admin",
    "member",
    "viewer",
}


@dataclass(frozen=True)
class OrganizationContext:
    user: User
    organization: Organization
    role: str


def get_current_user(
    access_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db_session),
) -> User:
    if not access_token:
        raise HTTPException(
            status_code=401,
            detail="Not authenticated",
        )

    try:
        payload = jwt.decode(
            access_token,
            settings.TOKEN_SECRET_KEY,
            algorithms=[settings.TOKEN_ALGORITHM],
        )

        user_id = int(payload.get("sub"))

    except (JWTError, TypeError, ValueError):
        raise HTTPException(
            status_code=401,
            detail="Invalid token",
        )

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    return user


def get_current_organization(
    organization_id: int = Header(alias="X-Organization-ID"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> OrganizationContext:
    organization = (
        db.query(Organization)
        .filter(Organization.id == organization_id)
        .first()
    )

    if organization is None or not organization.is_active:
        raise HTTPException(
            status_code=404,
            detail="Organization not found",
        )

    membership = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == organization.id,
            OrganizationMember.user_id == current_user.id,
        )
        .first()
    )

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="You are not a member of this organization",
        )

    if membership.role not in VALID_ORGANIZATION_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Invalid organization role",
        )

    return OrganizationContext(
        user=current_user,
        organization=organization,
        role=membership.role,
    )


def require_roles(*allowed_roles: str):
    if (
        not allowed_roles
        or not set(allowed_roles).issubset(VALID_ORGANIZATION_ROLES)
    ):
        raise ValueError("Invalid or missing organization roles")

    def role_checker(
        context: OrganizationContext = Depends(
            get_current_organization
        ),
    ) -> OrganizationContext:
        if context.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="Insufficient organization permissions",
            )

        return context

    return role_checker
