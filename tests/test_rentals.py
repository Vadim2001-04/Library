import pytest
from sqlalchemy.orm import Session
from datetime import date, timedelta

from app import crud, models, schemas


def test_create_rental_success(db: Session):
    user = crud.create_user(db, schemas.UserCreate(
        email="rentaltest@example.com",
        username="rentaltester",
        full_name="Rental Tester",
        password="password123"
    ))

    book = crud.create_book(db, schemas.BookCreate(
        title="Rental Test Book",
        author="Rental Test Author",
        isbn="1122334455667",
        total_copies=3,
        available_copies=3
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
    assert rental.status == "active"

    updated_book = crud.get_book(db, book.id)
    assert updated_book.available_copies == 2


def test_create_rental_unavailable_book(db: Session):
    user = crud.get_user_by_username(db, "rentaltester")
    book = crud.create_book(db, schemas.BookCreate(
        title="Unavailable Book",
        author="Test Author",
        isbn="9988776655443",
        total_copies=1,
        available_copies=0
    ))

    rental_data = schemas.RentalCreate(
        book_id=book.id,
        user_id=user.id,
        due_date=date.today() + timedelta(days=14)
    )

    rental = crud.create_rental(db, rental_data)
    assert rental is None


def test_get_rentals_with_filters(db: Session):
    user = crud.get_user_by_username(db, "rentaltester")
    book = crud.get_book_by_isbn(db, "1122334455667")

    rental2 = models.Rental(
        book_id=book.id,
        user_id=user.id,
        rental_date=date.today(),
        due_date=date.today() + timedelta(days=7),
        status="returned",
        return_date=date.today()
    )
    db.add(rental2)
    db.commit()

    all_rentals = crud.get_rentals(db)
    assert len(all_rentals) >= 2

    active_rentals = crud.get_rentals(db, status="active")
    assert all(r.status == "active" for r in active_rentals)

    returned_rentals = crud.get_rentals(db, status="returned")
    assert all(r.status == "returned" for r in returned_rentals)

    user_rentals = crud.get_rentals(db, user_id=user.id)
    assert all(r.user_id == user.id for r in user_rentals)

    book_rentals = crud.get_rentals(db, book_id=book.id)
    assert all(r.book_id == book.id for r in book_rentals)


def test_return_book_success(db: Session):
    active_rentals = crud.get_rentals(db, status="active")
    if active_rentals:
        rental = active_rentals[0]
        book_id = rental.book_id

        book_before = crud.get_book(db, book_id)
        available_before = book_before.available_copies

        returned_rental = crud.return_book(db, rental.id)

        assert returned_rental is not None
        assert returned_rental.return_date == date.today()
        assert returned_rental.status == "returned"

        book_after = crud.get_book(db, book_id)
        assert book_after.available_copies == available_before + 1


def test_return_already_returned_book(db: Session):
    returned_rentals = crud.get_rentals(db, status="returned")
    if returned_rentals:
        rental = returned_rentals[0]

        result = crud.return_book(db, rental.id)
        assert result is not None
        assert result.return_date == rental.return_date


def test_update_overdue_rentals(db: Session):
    user = crud.get_user_by_username(db, "rentaltester")
    book = crud.create_book(db, schemas.BookCreate(
        title="Overdue Test Book",
        author="Overdue Author",
        isbn="5544332211009",
        total_copies=2,
        available_copies=2
    ))

    overdue_rental = models.Rental(
        book_id=book.id,
        user_id=user.id,
        rental_date=date.today() - timedelta(days=30),
        due_date=date.today() - timedelta(days=15),  # Overdue by 15 days
        status="active"
    )
    db.add(overdue_rental)
    db.commit()

    updated_count = crud.update_overdue_rentals(db)
    assert updated_count >= 1

    updated_rental = crud.get_rental(db, overdue_rental.id)
    assert updated_rental.status == "overdue"


def test_rental_with_nonexistent_book(db: Session):
    user = crud.get_user_by_username(db, "rentaltester")

    rental_data = schemas.RentalCreate(
        book_id=99999,
        user_id=user.id,
        due_date=date.today() + timedelta(days=14)
    )

    rental = crud.create_rental(db, rental_data)
    assert rental is None


def test_rental_with_nonexistent_user(db: Session):
    book = crud.get_book_by_isbn(db, "1122334455667")

    rental_data = schemas.RentalCreate(
        book_id=book.id,
        user_id=99999,
        due_date=date.today() + timedelta(days=14)
    )

    rental = crud.create_rental(db, rental_data)
    assert rental is None