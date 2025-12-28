from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date
import pandas as pd
import io
from fastapi.responses import StreamingResponse

from .. import crud, schemas
from . import auth
from ..database import get_db

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/books")
def get_books_analytics(
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    return crud.get_books_analytics(db)


@router.get("/users")
def get_users_analytics(
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    return crud.get_users_analytics(db)


@router.get("/rentals")
def get_rentals_analytics(
        start_date: Optional[date] = Query(None),
        end_date: Optional[date] = Query(None),
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    return crud.get_rentals_analytics(db, start_date=start_date, end_date=end_date)


@router.get("/export/books")
def export_books_csv(
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    books = db.query(crud.models.Book).all()

    data = []
    for book in books:
        data.append({
            "ID": book.id,
            "Title": book.title,
            "Author": book.author,
            "ISBN": book.isbn,
            "Year": book.year,
            "Genre": book.genre,
            "Publisher": book.publisher,
            "Total Copies": book.total_copies,
            "Available Copies": book.available_copies,
            "Created At": book.created_at,
        })

    df = pd.DataFrame(data)

    stream = io.StringIO()
    df.to_csv(stream, index=False)

    return StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=books_export.csv"}
    )


@router.get("/export/rentals")
def export_rentals_csv(
        start_date: Optional[date] = Query(None),
        end_date: Optional[date] = Query(None),
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    query = db.query(crud.models.Rental)

    if start_date:
        query = query.filter(crud.models.Rental.rental_date >= start_date)
    if end_date:
        query = query.filter(crud.models.Rental.rental_date <= end_date)

    rentals = query.all()

    data = []
    for rental in rentals:
        data.append({
            "ID": rental.id,
            "Book ID": rental.book_id,
            "User ID": rental.user_id,
            "Rental Date": rental.rental_date,
            "Due Date": rental.due_date,
            "Return Date": rental.return_date,
            "Status": rental.status,
            "Created At": rental.created_at,
        })

    df = pd.DataFrame(data)

    stream = io.StringIO()
    df.to_csv(stream, index=False)

    return StreamingResponse(
        iter([stream.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=rentals_export.csv"}
    )