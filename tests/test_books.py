import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app import crud, models
from app.auth import create_access_token

client = TestClient(app)


def get_superuser_token():
    return create_access_token(data={"sub": "admin"})


def test_create_book_unauthorized():
    response = client.post(
        "/books/",
        json={
            "title": "Test Book",
            "author": "Test Author",
            "isbn": "1234567890",
            "total_copies": 5,
            "available_copies": 5
        }
    )
    assert response.status_code == 401


def test_create_book_authorized(db: Session):
    user = models.User(
        email="admin@example.com",
        username="admin",
        hashed_password="hashedpassword",
        is_superuser=True
    )
    db.add(user)
    db.commit()

    token = create_access_token(data={"sub": "admin"})

    response = client.post(
        "/books/",
        json={
            "title": "Test Book",
            "author": "Test Author",
            "isbn": "1234567890123",
            "total_copies": 5,
            "available_copies": 5
        },
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Book"
    assert data["author"] == "Test Author"


def test_get_books():
    response = client.get("/books/")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_get_book_by_id(db: Session):
    book = models.Book(
        title="Test Book 2",
        author="Test Author 2",
        isbn="9876543210123",
        total_copies=3,
        available_copies=3
    )
    db.add(book)
    db.commit()
    db.refresh(book)

    response = client.get(f"/books/{book.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Test Book 2"
    assert data["id"] == book.id


def test_search_books():
    response = client.get("/books/?search=Test")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


def test_update_book(db: Session):
    book = models.Book(
        title="Book to Update",
        author="Author",
        isbn="1111111111111",
        total_copies=2,
        available_copies=2
    )
    db.add(book)
    db.commit()
    db.refresh(book)

    token = create_access_token(data={"sub": "admin"})

    response = client.put(
        f"/books/{book.id}",
        json={"title": "Updated Book Title"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Book Title"