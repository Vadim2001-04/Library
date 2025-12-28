import pytest
from fastapi.testclient import TestClient
from datetime import date, timedelta

from app.main import app
from app.auth import create_access_token

client = TestClient(app)


def create_test_user_and_token():
    client.post(
        "/auth/register",
        json={
            "email": "api_test@example.com",
            "username": "apitest",
            "full_name": "API Test User",
            "password": "testpass123"
        }
    )

    response = client.post(
        "/auth/login",
        data={
            "username": "apitest",
            "password": "testpass123"
        }
    )
    return response.json()["access_token"]


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "endpoints" in data


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"


def test_protected_endpoint_unauthorized():
    response = client.get("/users/me")
    assert response.status_code == 401


def test_protected_endpoint_authorized():
    token = create_test_user_and_token()

    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "apitest"


def test_books_api_flow():
    response = client.get("/books/")
    assert response.status_code == 200

    token = create_access_token(data={"sub": "admin"})

    response = client.post(
        "/books/",
        json={
            "title": "API Test Book",
            "author": "API Test Author",
            "isbn": "9998887776665",
            "total_copies": 3,
            "available_copies": 3
        },
        headers={"Authorization": f"Bearer {token}"}
    )


def test_analytics_endpoints_protected():
    endpoints = [
        "/analytics/books",
        "/analytics/users",
        "/analytics/rentals",
        "/analytics/export/books",
        "/analytics/export/rentals"
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code == 401


def test_visualization_endpoints():
    endpoints = [
        "/visualization/dashboard",
        "/visualization/books-distribution",
        "/visualization/rentals-trend",
        "/visualization/user-activity"
    ]

    for endpoint in endpoints:
        response = client.get(endpoint)
        assert response.status_code in [200, 401, 403]


def test_error_handling():
    response = client.get("/non-existent-endpoint")
    assert response.status_code == 404

    response = client.get("/books/999999")
    assert response.status_code == 404