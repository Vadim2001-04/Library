from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from .. import crud, schemas
from . import auth
from ..database import get_db

router = APIRouter(prefix="/rentals", tags=["rentals"])


@router.post("/", response_model=schemas.RentalInDB, status_code=status.HTTP_201_CREATED)
def create_rental(
        rental: schemas.RentalCreate,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    user = crud.get_user(db, rental.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    db_rental = crud.create_rental(db, rental=rental)
    if not db_rental:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Book not available for rental"
        )

    return db_rental


@router.get("/", response_model=List[schemas.RentalWithDetails])
def read_rentals(
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        user_id: Optional[int] = Query(None),
        book_id: Optional[int] = Query(None),
        status: Optional[str] = Query(None),
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    rentals = crud.get_rentals(db, skip=skip, limit=limit,
                               user_id=user_id, book_id=book_id, status=status)

    result = []
    for rental in rentals:
        book = crud.get_book(db, rental.book_id)
        user = crud.get_user(db, rental.user_id)
        if book and user:
            result.append(schemas.RentalWithDetails(
                **rental.__dict__,
                book=schemas.BookInDB.from_orm(book),
                user=schemas.UserInDB.from_orm(user)
            ))

    return result


@router.get("/{rental_id}", response_model=schemas.RentalWithDetails)
def read_rental(
        rental_id: int,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    rental = crud.get_rental(db, rental_id=rental_id)
    if rental is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental not found"
        )

    book = crud.get_book(db, rental.book_id)
    user = crud.get_user(db, rental.user_id)

    if not book or not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated book or user not found"
        )

    return schemas.RentalWithDetails(
        **rental.__dict__,
        book=schemas.BookInDB.from_orm(book),
        user=schemas.UserInDB.from_orm(user)
    )


@router.post("/{rental_id}/return", response_model=schemas.RentalInDB)
def return_rental(
        rental_id: int,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    rental = crud.return_book(db, rental_id=rental_id)
    if not rental:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Rental not found"
        )

    return rental


@router.post("/update-overdue", status_code=status.HTTP_200_OK)
def update_overdue_rentals(
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    updated_count = crud.update_overdue_rentals(db)
    return {"updated_count": updated_count}


@router.get("/user/{user_id}", response_model=List[schemas.RentalWithDetails])
def get_user_rentals(
        user_id: int,
        skip: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    rentals = crud.get_rentals(db, skip=skip, limit=limit, user_id=user_id)

    result = []
    for rental in rentals:
        book = crud.get_book(db, rental.book_id)
        user = crud.get_user(db, rental.user_id)
        if book and user:
            result.append(schemas.RentalWithDetails(
                **rental.__dict__,
                book=schemas.BookInDB.from_orm(book),
                user=schemas.UserInDB.from_orm(user)
            ))

    return result