
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.core.database import get_db_session
from backend.core.deps import (
    OrganizationContext,
    get_current_organization,
    require_roles,
)
from backend.models.models import Organization
from backend.schemas.organization import (
    OrganizationResponse,
    OrganizationUpdate,
)


router = APIRouter(
    prefix="/organizations",
    tags=["Organizations"],
)


@router.get(
    "/",
    response_model=OrganizationResponse,
)
def get_organization(
    context: OrganizationContext = Depends(get_current_organization),
):
    return context.organization


@router.patch(
    "/",
    response_model=OrganizationResponse,
)
def update_organization(
    payload: OrganizationUpdate,
    context: OrganizationContext = Depends(
        require_roles("owner", "admin")
    ),
    db: Session = Depends(get_db_session),
):
    organization = (
        db.query(Organization)
        .filter(Organization.id == context.organization.id)
        .first()
    )

    if organization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    organization.name = payload.name.strip()

    if len(organization.name) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Organization name must contain at least 2 characters",
        )

    db.commit()
    db.refresh(organization)

    return organization
