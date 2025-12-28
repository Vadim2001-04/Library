from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, extract
from datetime import date
from typing import Optional
import calendar

from . import models, schemas
from app.routers.auth import get_password_hash


def get_user(db: Session, user_id: int):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()


def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = get_password_hash(user.password)
    db_user = models.User(
        email=user.email,
        username=user.username,
        full_name=user.full_name,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user(db: Session, user_id: int, user_update: schemas.UserUpdate):
    db_user = get_user(db, user_id)
    if not db_user:
        return None

    update_data = user_update.dict(exclude_unset=True)

    if "password" in update_data:
        update_data["hashed_password"] = get_password_hash(update_data.pop("password"))

    for field, value in update_data.items():
        setattr(db_user, field, value)

    db.commit()
    db.refresh(db_user)
    return db_user


def delete_user(db: Session, user_id: int):
    db_user = get_user(db, user_id)
    if not db_user:
        return False

    db.delete(db_user)
    db.commit()
    return True


def get_book(db: Session, book_id: int):
    return db.query(models.Book).filter(models.Book.id == book_id).first()


def get_book_by_isbn(db: Session, isbn: str):
    return db.query(models.Book).filter(models.Book.isbn == isbn).first()


def get_books(db: Session, skip: int = 0, limit: int = 100, search: Optional[str] = None):
    query = db.query(models.Book)

    if search:
        search_filter = or_(
            models.Book.title.ilike(f"%{search}%"),
            models.Book.author.ilike(f"%{search}%"),
            models.Book.isbn.ilike(f"%{search}%")
        )
        query = query.filter(search_filter)

    return query.offset(skip).limit(limit).all()


def create_book(db: Session, book: schemas.BookCreate):
    db_book = models.Book(**book.dict())
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


def update_book(db: Session, book_id: int, book_update: schemas.BookUpdate):
    db_book = get_book(db, book_id)
    if not db_book:
        return None

    update_data = book_update.dict(exclude_unset=True)

    for field, value in update_data.items():
        setattr(db_book, field, value)

    db.commit()
    db.refresh(db_book)
    return db_book


def delete_book(db: Session, book_id: int):
    db_book = get_book(db, book_id)
    if not db_book:
        return False

    db.delete(db_book)
    db.commit()
    return True


def get_rental(db: Session, rental_id: int):
    return db.query(models.Rental).filter(models.Rental.id == rental_id).first()


def get_rentals(db: Session, skip: int = 0, limit: int = 100,
                user_id: Optional[int] = None, book_id: Optional[int] = None,
                status: Optional[str] = None):
    query = db.query(models.Rental)

    if user_id:
        query = query.filter(models.Rental.user_id == user_id)
    if book_id:
        query = query.filter(models.Rental.book_id == book_id)
    if status:
        query = query.filter(models.Rental.status == status)

    return query.offset(skip).limit(limit).all()


def create_rental(db: Session, rental: schemas.RentalCreate):
    book = get_book(db, rental.book_id)
    if not book or book.available_copies <= 0:
        return None

    book.available_copies -= 1

    db_rental = models.Rental(**rental.dict())
    db.add(db_rental)
    db.commit()
    db.refresh(db_rental)
    return db_rental


def return_book(db: Session, rental_id: int):
    rental = get_rental(db, rental_id)
    if not rental:
        return None

    rental.return_date = date.today()
    rental.status = schemas.RentalStatus.RETURNED

    book = get_book(db, rental.book_id)
    if book:
        book.available_copies += 1

    db.commit()
    db.refresh(rental)
    return rental


def update_overdue_rentals(db: Session):
    today = date.today()
    overdue_rentals = db.query(models.Rental).filter(
        and_(
            models.Rental.due_date < today,
            models.Rental.status == schemas.RentalStatus.ACTIVE
        )
    ).all()

    for rental in overdue_rentals:
        rental.status = schemas.RentalStatus.OVERDUE

    db.commit()
    return len(overdue_rentals)


# Analytics functions
def get_books_analytics(db: Session):
    total_books = db.query(func.count(models.Book.id)).scalar()
    total_copies = db.query(func.sum(models.Book.total_copies)).scalar() or 0
    available_copies = db.query(func.sum(models.Book.available_copies)).scalar() or 0
    rented_copies = total_copies - available_copies

    most_popular_books = db.query(
        models.Book,
        func.count(models.Rental.id).label("rental_count")
    ).outerjoin(models.Rental).group_by(models.Book.id).order_by(
        func.count(models.Rental.id).desc()
    ).limit(10).all()

    return {
        "total_books": total_books,
        "total_copies": total_copies,
        "available_copies": available_copies,
        "rented_copies": rented_copies,
        "most_popular_books": [
            {
                "book": schemas.BookInDB.from_orm(book),
                "rental_count": count
            }
            for book, count in most_popular_books
        ]
    }


def get_users_analytics(db: Session):
    total_users = db.query(func.count(models.User.id)).scalar()
    active_users = db.query(func.count(models.User.id)).filter(models.User.is_active == True).scalar()
    superusers = db.query(func.count(models.User.id)).filter(models.User.is_superuser == True).scalar()

    most_active_users = db.query(
        models.User,
        func.count(models.Rental.id).label("rental_count")
    ).outerjoin(models.Rental).group_by(models.User.id).order_by(
        func.count(models.Rental.id).desc()
    ).limit(10).all()

    return {
        "total_users": total_users,
        "active_users": active_users,
        "superusers": superusers,
        "most_active_users": [
            {
                "user": schemas.UserInDB.from_orm(user),
                "rental_count": count
            }
            for user, count in most_active_users
        ]
    }


def get_rentals_analytics(db: Session, start_date: Optional[date] = None,
                          end_date: Optional[date] = None):
    query = db.query(models.Rental)

    if start_date:
        query = query.filter(models.Rental.rental_date >= start_date)
    if end_date:
        query = query.filter(models.Rental.rental_date <= end_date)

    total_rentals = query.count()

    status_breakdown = db.query(
        models.Rental.status,
        func.count(models.Rental.id).label("count")
    )

    if start_date:
        status_breakdown = status_breakdown.filter(models.Rental.rental_date >= start_date)
    if end_date:
        status_breakdown = status_breakdown.filter(models.Rental.rental_date <= end_date)

    status_breakdown = status_breakdown.group_by(models.Rental.status).all()

    monthly_rentals = db.query(
        extract('year', models.Rental.rental_date).label("year"),
        extract('month', models.Rental.rental_date).label("month"),
        func.count(models.Rental.id).label("count")
    ).group_by("year", "month").order_by("year", "month").all()

    return {
        "total_rentals": total_rentals,
        "status_breakdown": {status: count for status, count in status_breakdown},
        "monthly_rentals": [
            {
                "year": int(year),
                "month": int(month),
                "month_name": calendar.month_name[int(month)],
                "count": count
            }
            for year, month, count in monthly_rentals
        ]
    }