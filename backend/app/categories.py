from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.auth import get_current_user
from app.database import get_db
from app.models import Category, User

router = APIRouter(prefix="/api/categories", tags=["Categories"])
Kind = Literal["income", "expense"]
DEFAULTS = {"income": ["Salary", "Freelance", "Other income"], "expense": ["Food", "Travel", "Shopping", "Bills", "Rent", "Health", "Entertainment", "Other expense"]}

class CategoryInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    kind: Kind

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str):
        value = " ".join(value.split())
        if not value:
            raise ValueError("Category name cannot be blank")
        return value

class CategoryResponse(CategoryInput):
    model_config = ConfigDict(from_attributes=True)
    id: int

def owned(db: Session, user_id: int, category_id: int):
    item = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user_id))
    if item is None:
        raise HTTPException(404, "Category not found")
    return item

def commit(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Category already exists or is referenced by financial records")

@router.get("", response_model=list[CategoryResponse])
def list_categories(kind: Kind | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(Category).where(Category.user_id == user.id)
    if kind is not None:
        stmt = stmt.where(Category.kind == kind)
    return list(db.scalars(stmt.order_by(Category.kind, Category.name, Category.id)))

@router.post("", response_model=CategoryResponse, status_code=201)
def create_category(data: CategoryInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = Category(user_id=user.id, **data.model_dump())
    db.add(item)
    commit(db)
    db.refresh(item)
    return item

@router.post("/defaults", response_model=list[CategoryResponse])
def seed_defaults(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Serialize default seeding for the same user on PostgreSQL.
    db.execute(select(User.id).where(User.id == user.id).with_for_update())
    existing = list(db.scalars(select(Category).where(Category.user_id == user.id)))
    keys = {(c.kind, c.name) for c in existing}
    for kind, names in DEFAULTS.items():
        for name in names:
            if (kind, name) not in keys:
                db.add(Category(user_id=user.id, name=name, kind=kind))
    commit(db)
    return list(db.scalars(select(Category).where(Category.user_id == user.id).order_by(Category.kind, Category.name, Category.id)))

@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return owned(db, user.id, category_id)

@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, data: CategoryInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = owned(db, user.id, category_id)
    if item.kind != data.kind:
        raise HTTPException(422, "Category type cannot be changed; create a new category instead")
    item.name = data.name
    commit(db)
    db.refresh(item)
    return item

@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(owned(db, user.id, category_id))
    commit(db)
    return Response(status_code=204)
