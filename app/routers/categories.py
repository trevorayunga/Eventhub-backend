from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryRead

router = APIRouter(prefix="/categories", tags=["Categories"])

# reading is public, changing needs an admin
admin_only = [Depends(require_role("admin"))]


@router.get("/", response_model=list[CategoryRead], summary="List all categories")
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category)).all()


@router.post(
    "/",
    response_model=CategoryRead,
    status_code=201,
    summary="Create a category",
    dependencies=admin_only,
)
def create_category(data: CategoryCreate, db: Session = Depends(get_db)):
    category = Category(name=data.name)
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


@router.get("/{category_id}", response_model=CategoryRead, summary="Get one category")
def get_category(category_id: int, db: Session = Depends(get_db)):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.delete(
    "/{category_id}",
    status_code=204,
    summary="Delete a category",
    dependencies=admin_only,
)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    db.delete(category)
    db.commit()


@router.put(
    "/{category_id}",
    response_model=CategoryRead,
    summary="Update a category",
    dependencies=admin_only,
)
def update_category(category_id: int, data: CategoryCreate, db: Session = Depends(get_db)):
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    category.name = data.name
    db.commit()
    db.refresh(category)
    return category