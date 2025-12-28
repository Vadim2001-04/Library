from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from .. import crud, schemas
from . import auth
from ..database import get_db

router = APIRouter(prefix="/books", tags=["books"])


@router.post("/", response_model=schemas.BookInDB, status_code=status.HTTP_201_CREATED)
def create_book(
        book: schemas.BookCreate,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    db_book = crud.get_book_by_isbn(db, isbn=book.isbn)
    if db_book:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Book with this ISBN already exists"
        )

    return crud.create_book(db=db, book=book)


@router.get("/", response_model=List[schemas.BookInDB])
def read_books(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        search: Optional[str] = Query(None),
        db: Session = Depends(get_db)
):
    """Get list of books with optional search"""
    books = crud.get_books(db, skip=skip, limit=limit, search=search)
    return books


@router.get("/{book_id}", response_model=schemas.BookInDB)
def read_book(
        book_id: int,
        db: Session = Depends(get_db)
):
    db_book = crud.get_book(db, book_id=book_id)
    if db_book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    return db_book


@router.put("/{book_id}", response_model=schemas.BookInDB)
def update_book(
        book_id: int,
        book_update: schemas.BookUpdate,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    db_book = crud.update_book(db, book_id=book_id, book_update=book_update)
    if db_book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    return db_book


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
        book_id: int,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    success = crud.delete_book(db, book_id=book_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Book not found"
        )
    return None