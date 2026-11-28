import re
import unicodedata

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..core.config import (
    clear_jwt_cookie,
    create_access_token,
    hash_password,
    pwd_context,
    set_jwt_cookie,
)
from ..core.database import get_db_session
from ..models.models import User, Organization, OrganizationMember
from ..schemas.auth import LoginRequest, UserCreate, UserResponse


router = APIRouter(prefix="/auth", tags=["Authentication"])


def generate_unique_slug(db: Session, name: str) -> str:
    normalized = unicodedata.normalize("NFKD", name)
    normalized = normalized.encode("ascii", "ignore").decode("ascii")
    base_slug = re.sub(r"[^a-z0-9]+", "-", normalized.lower()).strip("-")

    if not base_slug:
        base_slug = "workspace"

    slug = base_slug
    counter = 1

    while db.query(Organization).filter(Organization.slug == slug).first():
        counter += 1
        slug = f"{base_slug}-{counter}"

    return slug


@router.get("/test")
def test_auth():
    return {"message": "This is the auth test endpoint", "status": "success"}


@router.post("/register", response_model=UserResponse)
def register_user(
    user: UserCreate,
    db: Session = Depends(get_db_session),
):
    existing_user = db.query(User).filter(User.email == user.email).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    organization_name = (
        user.organization_name.strip()
        if user.organization_name and user.organization_name.strip()
        else f"{user.email.split('@')[0]} Workspace"
    )

    try:
        new_user = User(
            email=user.email,
            hashed_password=hash_password(user.password),
        )

        db.add(new_user)
        db.flush()

        organization = Organization(
            name=organization_name,
            slug=generate_unique_slug(db, organization_name),
        )

        db.add(organization)
        db.flush()

        membership = OrganizationMember(
            user_id=new_user.id,
            organization_id=organization.id,
            role="owner",
        )

        db.add(membership)
        db.commit()
        db.refresh(new_user)

        return new_user

    except Exception:
        db.rollback()
        raise


@router.post("/login", response_model=dict)
def login(
    data: LoginRequest,
    response: Response,
    db: Session = Depends(get_db_session),
):
    user = db.query(User).filter(User.email == data.email).first()

    if not user or not pwd_context.verify(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": str(user.id)})
    set_jwt_cookie(response, token)

    return {"message": "Logged in successfully", "access_token": token}


@router.post("/logout", response_model=dict)
def logout(response: Response):
    clear_jwt_cookie(response)
    return {"message": "Logged out"}
