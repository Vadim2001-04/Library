import pytest
from sqlalchemy.orm import Session
from datetime import date, timedelta
import calendar

from app import crud, models, schemas


def test_get_books_analytics_comprehensive(db: Session):
    analytics = crud.get_books_analytics(db)

    required_fields = ["total_books", "total_copies", "available_copies",
                       "rented_copies", "most_popular_books"]
    for field in required_fields:
        assert field in analytics

    assert isinstance(analytics["total_books"], int)
    assert isinstance(analytics["total_copies"], int)
    assert isinstance(analytics["available_copies"], int)
    assert isinstance(analytics["rented_copies"], int)
    assert isinstance(analytics["most_popular_books"], list)

    assert analytics["rented_copies"] == analytics["total_copies"] - analytics["available_copies"]


def test_get_users_analytics_comprehensive(db: Session):
    analytics = crud.get_users_analytics(db)

    required_fields = ["total_users", "active_users", "superusers", "most_active_users"]
    for field in required_fields:
        assert field in analytics

    assert isinstance(analytics["total_users"], int)
    assert isinstance(analytics["active_users"], int)
    assert isinstance(analytics["superusers"], int)
    assert isinstance(analytics["most_active_users"], list)

    assert analytics["active_users"] <= analytics["total_users"]
    assert analytics["superusers"] <= analytics["total_users"]


def test_get_rentals_analytics_with_dates(db: Session):
    user = crud.create_user(db, schemas.UserCreate(
        email="analytics@example.com",
        username="analyticsuser",
        full_name="Analytics User",
        password="password123"
    ))

    book = crud.create_book(db, schemas.BookCreate(
        title="Analytics Book",
        author="Analytics Author",
        isbn="7778889990001",
        total_copies=5,
        available_copies=5
    ))

    dates = [
        date.today() - timedelta(days=30),
        date.today() - timedelta(days=15),
        date.today()
    ]

    for rental_date in dates:
        rental = models.Rental(
            book_id=book.id,
            user_id=user.id,
            rental_date=rental_date,
            due_date=rental_date + timedelta(days=14),
            status="returned"
        )
        db.add(rental)
    db.commit()

    analytics = crud.get_rentals_analytics(db)
    assert "total_rentals" in analytics
    assert "status_breakdown" in analytics
    assert "monthly_rentals" in analytics

    start_date = date.today() - timedelta(days=20)
    end_date = date.today()

    filtered_analytics = crud.get_rentals_analytics(db, start_date=start_date, end_date=end_date)
    assert filtered_analytics["total_rentals"] >= 0

    assert filtered_analytics["total_rentals"] <= analytics["total_rentals"]


def test_monthly_rentals_format(db: Session):
    analytics = crud.get_rentals_analytics(db)

    if analytics["monthly_rentals"]:
        for monthly_data in analytics["monthly_rentals"]:
            assert "year" in monthly_data
            assert "month" in monthly_data
            assert "month_name" in monthly_data
            assert "count" in monthly_data

            assert monthly_data["month_name"] == calendar.month_name[monthly_data["month"]]

            assert isinstance(monthly_data["year"], int)
            assert isinstance(monthly_data["month"], int)
            assert isinstance(monthly_data["count"], int)


def test_status_breakdown_format(db: Session):
    analytics = crud.get_rentals_analytics(db)

    status_breakdown = analytics["status_breakdown"]
    assert isinstance(status_breakdown, dict)

    valid_statuses = ["active", "returned", "overdue"]
    for status in status_breakdown.keys():
        assert status in valid_statuses

    for count in status_breakdown.values():
        assert isinstance(count, int)
        assert count >= 0


def test_most_popular_books_format(db: Session):
    analytics = crud.get_books_analytics(db)

    most_popular = analytics["most_popular_books"]
    assert isinstance(most_popular, list)

    if most_popular:
        for item in most_popular:
            assert "book" in item
            assert "rental_count" in item

            book_data = item["book"]
            assert "id" in book_data
            assert "title" in book_data
            assert "author" in book_data

            assert isinstance(item["rental_count"], int)
            assert item["rental_count"] >= 0


def test_most_active_users_format(db: Session):
    analytics = crud.get_users_analytics(db)

    most_active = analytics["most_active_users"]
    assert isinstance(most_active, list)

    if most_active:
        for item in most_active:
            assert "user" in item
            assert "rental_count" in item

            user_data = item["user"]
            assert "id" in user_data
            assert "username" in user_data
            assert "email" in user_data

            assert isinstance(item["rental_count"], int)
            assert item["rental_count"] >= 0