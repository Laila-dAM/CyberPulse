from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from backend.core.database import get_db_session
from backend.core.deps import (
    OrganizationContext,
    get_current_organization,
    require_roles,
)
from backend.models.models import OrganizationMember, User
from backend.schemas.organization import (
    OrganizationMemberCreate,
    OrganizationMemberResponse,
    OrganizationMemberRoleUpdate,
)


router = APIRouter(
    prefix="/organizations/members",
    tags=["Organization Members"],
)


def get_membership(db: Session, organization_id: int, user_id: int):
    return (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.user_id == user_id,
        )
        .first()
    )


def ensure_admin_can_manage(
    context: OrganizationContext,
    membership: OrganizationMember,
):
    if context.role == "admin" and membership.role in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins can only manage members and viewers",
        )


def ensure_owner_remains(
    db: Session,
    organization_id: int,
    membership: OrganizationMember,
):
    if membership.role != "owner":
        return

    owner_count = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.role == "owner",
        )
        .count()
    )

    if owner_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The organization must have at least one owner",
        )


def member_response(membership: OrganizationMember):
    return {
        "user_id": membership.user.id,
        "email": membership.user.email,
        "role": membership.role,
        "created_at": membership.created_at,
    }


@router.get("/", response_model=list[OrganizationMemberResponse])
def list_members(
    context: OrganizationContext = Depends(get_current_organization),
    db: Session = Depends(get_db_session),
):
    memberships = (
        db.query(OrganizationMember)
        .filter(
            OrganizationMember.organization_id == context.organization.id
        )
        .join(User, User.id == OrganizationMember.user_id)
        .order_by(OrganizationMember.created_at.asc())
        .all()
    )

    return [member_response(item) for item in memberships]


@router.post(
    "/",
    response_model=OrganizationMemberResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    payload: OrganizationMemberCreate,
    context: OrganizationContext = Depends(
        require_roles("owner", "admin")
    ),
    db: Session = Depends(get_db_session),
):
    if context.role == "admin" and payload.role in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins can only add members and viewers",
        )

    user = db.query(User).filter(User.email == payload.email).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if get_membership(db, context.organization.id, user.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User is already a member of this organization",
        )

    membership = OrganizationMember(
        organization_id=context.organization.id,
        user_id=user.id,
        role=payload.role,
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return member_response(membership)


@router.patch(
    "/{user_id}/role",
    response_model=OrganizationMemberResponse,
)
def update_member_role(
    user_id: int,
    payload: OrganizationMemberRoleUpdate,
    context: OrganizationContext = Depends(
        require_roles("owner", "admin")
    ),
    db: Session = Depends(get_db_session),
):
    membership = get_membership(
        db,
        context.organization.id,
        user_id,
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization member not found",
        )

    ensure_admin_can_manage(context, membership)

    if context.role == "admin" and payload.role in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot assign owner or admin roles",
        )

    if membership.role == "owner" and payload.role != "owner":
        ensure_owner_remains(
            db,
            context.organization.id,
            membership,
        )

    membership.role = payload.role
    db.commit()
    db.refresh(membership)

    return member_response(membership)


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_member(
    user_id: int,
    context: OrganizationContext = Depends(
        require_roles("owner", "admin")
    ),
    db: Session = Depends(get_db_session),
):
    membership = get_membership(
        db,
        context.organization.id,
        user_id,
    )

    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization member not found",
        )

    ensure_admin_can_manage(context, membership)

    ensure_owner_remains(
        db,
        context.organization.id,
        membership,
    )

    db.delete(membership)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
