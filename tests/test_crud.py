import pytest
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app import crud, models, schemas
from app.auth import get_password_hash


def test_create_user(db: Session):
    user_data = schemas.UserCreate(
        email="test@example.com",
        username="testuser",
        full_name="Test User",
        password="testpassword123"
    )

    user = crud.create_user(db, user_data)
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    assert hasattr(user, "hashed_password")


def test_get_user_by_email(db: Session):
    user = crud.get_user_by_email(db, "test@example.com")
    assert user is not None
    assert user.email == "test@example.com"


def test_get_user_by_username(db: Session):
    user = crud.get_user_by_username(db, "testuser")
    assert user is not None
    assert user.username == "testuser"


def test_update_user(db: Session):
    user = crud.get_user_by_username(db, "testuser")
    update_data = schemas.UserUpdate(full_name="Updated Name")

    updated_user = crud.update_user(db, user.id, update_data)
    assert updated_user.full_name == "Updated Name"


def test_create_book(db: Session):
    book_data = schemas.BookCreate(
        title="Test Book",
        author="Test Author",
        isbn="9783161484100",
        total_copies=5,
        available_copies=5
    )

    book = crud.create_book(db, book_data)
    assert book.title == "Test Book"
    assert book.author == "Test Author"
    assert book.isbn == "9783161484100"


def test_get_books_with_search(db: Session):
    book_data = schemas.BookCreate(
        title="Python Programming",
        author="Guido van Rossum",
        isbn="9780134853987",
        total_copies=3,
        available_copies=3
    )
    crud.create_book(db, book_data)

    books = crud.get_books(db, search="Python")
    assert len(books) > 0
    assert any("Python" in book.title for book in books)

    books = crud.get_books(db, search="Guido")
    assert len(books) > 0
    assert any("Guido" in book.author for book in books)


def test_create_rental(db: Session):
    user = crud.create_user(db, schemas.UserCreate(
        email="renter@example.com",
        username="renter",
        full_name="Renter User",
        password="password123"
    ))

    book = crud.create_book(db, schemas.BookCreate(
        title="Rental Book",
        author="Rental Author",
        isbn="1231231231231",
        total_copies=2,
        available_copies=2
    ))

    rental_data = schemas.RentalCreate(
        book_id=book.id,
        user_id=user.id,
        due_date=date.today() + timedelta(days=14)
    )

    rental = crud.create_rental(db, rental_data)
    assert rental is not None
    assert rental.book_id == book.id
    assert rental.user_id == user.id

    updated_book = crud.get_book(db, book.id)
    assert updated_book.available_copies == 1


def test_return_book(db: Session):
    rentals = crud.get_rentals(db, status="active")
    if rentals:
        rental = rentals[0]
        book_id = rental.book_id

        book_before = crud.get_book(db, book_id)
        available_before = book_before.available_copies

        returned_rental = crud.return_book(db, rental.id)
        assert returned_rental is not None
        assert returned_rental.return_date is not None
        assert returned_rental.status == "returned"

        book_after = crud.get_book(db, book_id)
        assert book_after.available_copies == available_before + 1


def test_books_analytics(db: Session):
    analytics = crud.get_books_analytics(db)
    assert "total_books" in analytics
    assert "total_copies" in analytics
    assert "available_copies" in analytics
    assert "most_popular_books" in analytics
    assert isinstance(analytics["total_books"], int)


def test_users_analytics(db: Session):
    analytics = crud.get_users_analytics(db)
    assert "total_users" in analytics
    assert "active_users" in analytics
    assert "superusers" in analytics
    assert "most_active_users" in analytics