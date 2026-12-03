
"""Metrics API endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..core.database import get_db_session
from ..core.deps import (
    OrganizationContext,
    get_current_organization,
)
from ..models.metric import Metric
from ..schemas.metric import Metric as MetricSchema


router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("/test")
def test_metrics():
    """Return a test metric."""
    return {
        "id": 1,
        "cpu": 55.5,
        "ram": 70.2,
        "disk": 80.1,
        "network": 120.5,
        "temperature": 65.3,
        "timestamp": datetime.now(timezone.utc),
    }


@router.get("/", response_model=list[MetricSchema])
def get_all_metrics(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    context: OrganizationContext = Depends(get_current_organization),
    db: Session = Depends(get_db_session),
):
    """Return paginated metrics belonging to the current organization."""
    return (
        db.query(Metric)
        .filter(
            Metric.organization_id == context.organization.id
        )
        .order_by(Metric.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/latest", response_model=MetricSchema)
def get_latest_metric(
    context: OrganizationContext = Depends(get_current_organization),
    db: Session = Depends(get_db_session),
):
    """Return the latest metric belonging to the current organization."""
    latest_metric = (
        db.query(Metric)
        .filter(
            Metric.organization_id == context.organization.id
        )
        .order_by(Metric.timestamp.desc())
        .first()
    )

    if latest_metric is not None:
        return latest_metric

    return {
        "id": 0,
        "timestamp": datetime.now(timezone.utc),
        "cpu": 0.0,
        "ram": 0.0,
        "disk": 0.0,
        "network": 0.0,
        "temperature": 0.0,
    }


@router.get("/history", response_model=list[MetricSchema])
def get_metric_history(
    start: datetime | None = None,
    end: datetime | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    context: OrganizationContext = Depends(get_current_organization),
    db: Session = Depends(get_db_session),
):
    """Return organization metrics within an optional date range."""
    if start is not None and end is not None and start > end:
        raise HTTPException(
            status_code=400,
            detail="Start date must be before or equal to end date",
        )

    query = db.query(Metric).filter(
        Metric.organization_id == context.organization.id
    )

    if start is not None:
        query = query.filter(Metric.timestamp >= start)

    if end is not None:
        query = query.filter(Metric.timestamp <= end)

    return (
        query
        .order_by(Metric.timestamp.desc())
        .limit(limit)
        .all()
    )
