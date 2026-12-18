
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.core.database import get_db_session
from backend.core.deps import (
    OrganizationContext,
    get_current_organization,
    require_roles,
)
from backend.models.device import Device
from backend.schemas.device import (
    DeviceCreate,
    DeviceResponse,
    DeviceUpdate,
)


router = APIRouter(
    prefix="/devices",
    tags=["Devices"],
)


@router.post(
    "/",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_device(
    device_data: DeviceCreate,
    db: Session = Depends(get_db_session),
    context: OrganizationContext = Depends(
        require_roles("owner", "admin", "member")
    ),
):
    device = Device(
        organization_id=context.organization.id,
        name=device_data.name,
        hostname=device_data.hostname,
        operating_system=device_data.operating_system,
        status="offline",
    )

    db.add(device)
    db.commit()
    db.refresh(device)

    return device


@router.get(
    "/",
    response_model=list[DeviceResponse],
)
def list_devices(
    db: Session = Depends(get_db_session),
    context: OrganizationContext = Depends(get_current_organization),
):
    return (
        db.query(Device)
        .filter(Device.organization_id == context.organization.id)
        .order_by(Device.id.asc())
        .all()
    )


@router.get(
    "/{device_id}",
    response_model=DeviceResponse,
)
def get_device(
    device_id: int,
    db: Session = Depends(get_db_session),
    context: OrganizationContext = Depends(get_current_organization),
):
    device = (
        db.query(Device)
        .filter(
            Device.id == device_id,
            Device.organization_id == context.organization.id,
        )
        .first()
    )

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found",
        )

    return device


@router.patch(
    "/{device_id}",
    response_model=DeviceResponse,
)
def update_device(
    device_id: int,
    device_data: DeviceUpdate,
    db: Session = Depends(get_db_session),
    context: OrganizationContext = Depends(
        require_roles("owner", "admin", "member")
    ),
):
    device = (
        db.query(Device)
        .filter(
            Device.id == device_id,
            Device.organization_id == context.organization.id,
        )
        .first()
    )

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found",
        )

    update_data = device_data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    for field, value in update_data.items():
        setattr(device, field, value)

    db.commit()
    db.refresh(device)

    return device


@router.delete(
    "/{device_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_device(
    device_id: int,
    db: Session = Depends(get_db_session),
    context: OrganizationContext = Depends(
        require_roles("owner", "admin")
    ),
):
    device = (
        db.query(Device)
        .filter(
            Device.id == device_id,
            Device.organization_id == context.organization.id,
        )
        .first()
    )

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Device not found",
        )

    db.delete(device)
    db.commit()

    return None
