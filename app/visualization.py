from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session
import pandas as pd
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64
from datetime import datetime, timedelta
from typing import Optional

from . import crud, auth, schemas
from .database import get_db

router = APIRouter(prefix="/visualization", tags=["visualization"])


def create_matplotlib_figure():
    """Create a matplotlib figure with custom styling"""
    plt.style.use('seaborn-v0_8-darkgrid')
    fig, ax = plt.subplots(figsize=(10, 6))
    return fig, ax


def figure_to_base64(fig):
    """Convert matplotlib figure to base64 string"""
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img_base64


@router.get("/books-distribution")
def visualize_books_distribution(
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    books = db.query(crud.models.Book).all()

    if not books:
        raise HTTPException(status_code=404, detail="No books found")

    data = []
    for book in books:
        data.append({
            "title": book.title,
            "author": book.author,
            "genre": book.genre or "Unknown",
            "total_copies": book.total_copies,
            "available_copies": book.available_copies
        })

    df = pd.DataFrame(data)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    genre_counts = df['genre'].value_counts()
    ax1.pie(genre_counts.values, labels=genre_counts.index, autopct='%1.1f%%')
    ax1.set_title('Book Distribution by Genre')

    genre_availability = df.groupby('genre').agg({
        'total_copies': 'sum',
        'available_copies': 'sum'
    }).reset_index()

    x = range(len(genre_availability))
    width = 0.35
    ax2.bar([i - width / 2 for i in x], genre_availability['total_copies'], width, label='Total Copies')
    ax2.bar([i + width / 2 for i in x], genre_availability['available_copies'], width, label='Available Copies')
    ax2.set_xlabel('Genre')
    ax2.set_ylabel('Number of Copies')
    ax2.set_title('Copies Availability by Genre')
    ax2.set_xticks(x)
    ax2.set_xticklabels(genre_availability['genre'], rotation=45, ha='right')
    ax2.legend()

    plt.tight_layout()

    img_base64 = figure_to_base64(fig)

    html_content = f"""
    <html>
        <head>
            <title>Books Distribution Visualization</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                h1 {{ color: #333; }}
                .image-container {{ margin: 20px 0; text-align: center; }}
                img {{ max-width: 100%; height: auto; border: 1px solid #ddd; padding: 5px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Books Distribution Visualization</h1>
                <div class="image-container">
                    <img src="data:image/png;base64,{img_base64}" alt="Books Distribution Charts">
                </div>
                <p>Total books: {len(books)}</p>
                <p>Total genres: {len(genre_counts)}</p>
            </div>
        </body>
    </html>
    """

    return HTMLResponse(content=html_content)


@router.get("/rentals-trend")
def visualize_rentals_trend(
        days: Optional[int] = 30,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=days)

    query = db.query(crud.models.Rental).filter(
        crud.models.Rental.rental_date >= start_date
    )

    rentals = query.all()

    if not rentals:
        raise HTTPException(status_code=404, detail="No rentals found in the specified period")

    data = []
    for rental in rentals:
        data.append({
            "date": rental.rental_date,
            "status": rental.status,
            "book_id": rental.book_id,
            "user_id": rental.user_id
        })

    df = pd.DataFrame(data)
    df['date'] = pd.to_datetime(df['date'])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 10))

    daily_rentals = df.groupby(df['date'].dt.date).size()
    ax1.plot(daily_rentals.index, daily_rentals.values, marker='o', linewidth=2)
    ax1.set_xlabel('Date')
    ax1.set_ylabel('Number of Rentals')
    ax1.set_title(f'Daily Rentals Trend (Last {days} Days)')
    ax1.grid(True, alpha=0.3)
    ax1.tick_params(axis='x', rotation=45)

    status_counts = df['status'].value_counts()
    colors = {'active': 'blue', 'returned': 'green', 'overdue': 'red'}
    status_colors = [colors.get(status, 'gray') for status in status_counts.index]

    ax2.bar(status_counts.index, status_counts.values, color=status_colors)
    ax2.set_xlabel('Status')
    ax2.set_ylabel('Count')
    ax2.set_title('Rental Status Distribution')

    for i, v in enumerate(status_counts.values):
        ax2.text(i, v + 0.5, str(v), ha='center')

    plt.tight_layout()

    img_base64 = figure_to_base64(fig)

    total_rentals = len(rentals)
    active_rentals = len([r for r in rentals if r.status == 'active'])
    returned_rentals = len([r for r in rentals if r.status == 'returned'])
    overdue_rentals = len([r for r in rentals if r.status == 'overdue'])

    html_content = f"""
    <html>
        <head>
            <title>Rentals Trend Visualization</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                h1 {{ color: #333; }}
                .image-container {{ margin: 20px 0; text-align: center; }}
                img {{ max-width: 100%; height: auto; border: 1px solid #ddd; padding: 5px; }}
                .stats {{ background: #f5f5f5; padding: 20px; border-radius: 5px; margin: 20px 0; }}
                .stat-item {{ margin: 10px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Rentals Trend Visualization (Last {days} Days)</h1>

                <div class="stats">
                    <h3>Statistics</h3>
                    <div class="stat-item"><strong>Total Rentals:</strong> {total_rentals}</div>
                    <div class="stat-item"><strong>Active Rentals:</strong> {active_rentals}</div>
                    <div class="stat-item"><strong>Returned Rentals:</strong> {returned_rentals}</div>
                    <div class="stat-item"><strong>Overdue Rentals:</strong> {overdue_rentals}</div>
                    <div class="stat-item"><strong>Period:</strong> {start_date} to {end_date}</div>
                </div>

                <div class="image-container">
                    <img src="data:image/png;base64,{img_base64}" alt="Rentals Trend Charts">
                </div>
            </div>
        </body>
    </html>
    """

    return HTMLResponse(content=html_content)


@router.get("/user-activity")
def visualize_user_activity(
        top_n: Optional[int] = 10,
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    users = db.query(crud.models.User).all()

    if not users:
        raise HTTPException(status_code=404, detail="No users found")

    user_activity = []
    for user in users:
        rental_count = db.query(crud.models.Rental).filter(
            crud.models.Rental.user_id == user.id
        ).count()

        user_activity.append({
            "username": user.username,
            "full_name": user.full_name or user.username,
            "email": user.email,
            "rental_count": rental_count,
            "is_active": user.is_active,
            "join_date": user.created_at.date()
        })

    df = pd.DataFrame(user_activity)
    df = df.sort_values('rental_count', ascending=False).head(top_n)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))

    bars = ax1.barh(range(len(df)), df['rental_count'])
    ax1.set_yticks(range(len(df)))
    ax1.set_yticklabels(df['full_name'])
    ax1.set_xlabel('Number of Rentals')
    ax1.set_title(f'Top {top_n} Most Active Users')
    ax1.invert_yaxis()

    for i, v in enumerate(df['rental_count']):
        ax1.text(v + 0.5, i, str(v), va='center')

    ax2.pie(df['rental_count'], labels=df['full_name'], autopct='%1.1f%%')
    ax2.set_title('Activity Distribution Among Top Users')

    plt.tight_layout()

    img_base64 = figure_to_base64(fig)

    html_content = f"""
    <html>
        <head>
            <title>User Activity Visualization</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; }}
                .container {{ max-width: 1200px; margin: 0 auto; }}
                h1 {{ color: #333; }}
                .image-container {{ margin: 20px 0; text-align: center; }}
                img {{ max-width: 100%; height: auto; border: 1px solid #ddd; padding: 5px; }}
                .table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                .table th, .table td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                .table th {{ background-color: #f2f2f2; }}
                .table tr:nth-child(even) {{ background-color: #f9f9f9; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>User Activity Visualization</h1>

                <div class="image-container">
                    <img src="data:image/png;base64,{img_base64}" alt="User Activity Charts">
                </div>

                <h3>Top {top_n} Most Active Users</h3>
                <table class="table">
                    <thead>
                        <tr>
                            <th>Rank</th>
                            <th>Username</th>
                            <th>Full Name</th>
                            <th>Email</th>
                            <th>Rental Count</th>
                            <th>Join Date</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {"".join([
        f'<tr><td>{i + 1}</td><td>{row["username"]}</td><td>{row["full_name"]}</td><td>{row["email"]}</td><td>{row["rental_count"]}</td><td>{row["join_date"]}</td><td>{"Active" if row["is_active"] else "Inactive"}</td></tr>'
        for i, row in df.iterrows()
    ])}
                    </tbody>
                </table>
            </div>
        </body>
    </html>
    """

    return HTMLResponse(content=html_content)


@router.get("/dashboard")
def visualization_dashboard(
        db: Session = Depends(get_db),
        current_user: schemas.UserInDB = Depends(auth.get_current_superuser)
):
    books = db.query(crud.models.Book).all()
    users = db.query(crud.models.User).all()
    rentals = db.query(crud.models.Rental).all()

    total_books = len(books)
    total_users = len(users)
    total_rentals = len(rentals)

    available_copies = sum(book.available_copies for book in books)
    total_copies = sum(book.total_copies for book in books)

    active_rentals = len([r for r in rentals if r.status == 'active'])
    returned_rentals = len([r for r in rentals if r.status == 'returned'])
    overdue_rentals = len([r for r in rentals if r.status == 'overdue'])

    html_content = f"""
    <html>
        <head>
            <title>Library Analytics Dashboard</title>
            <style>
                body {{
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    max-width: 1400px;
                    margin: 0 auto;
                }}
                .header {{
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 30px;
                    border-radius: 10px;
                    margin-bottom: 30px;
                    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
                }}
                .stats-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 20px;
                    margin-bottom: 30px;
                }}
                .stat-card {{
                    background: white;
                    padding: 25px;
                    border-radius: 10px;
                    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
                    text-align: center;
                    transition: transform 0.3s;
                }}
                .stat-card:hover {{
                    transform: translateY(-5px);
                    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
                }}
                .stat-card h3 {{
                    color: #666;
                    margin-bottom: 10px;
                    font-size: 16px;
                    text-transform: uppercase;
                    letter-spacing: 1px;
                }}
                .stat-card .value {{
                    font-size: 36px;
                    font-weight: bold;
                    color: #333;
                    margin: 10px 0;
                }}
                .stat-card .subtext {{
                    color: #888;
                    font-size: 14px;
                }}
                .charts-grid {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
                    gap: 30px;
                    margin-bottom: 30px;
                }}
                .chart-container {{
                    background: white;
                    padding: 20px;
                    border-radius: 10px;
                    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
                }}
                .chart-container h3 {{
                    color: #333;
                    margin-bottom: 20px;
                    padding-bottom: 10px;
                    border-bottom: 2px solid #f0f0f0;
                }}
                .chart-image {{
                    width: 100%;
                    height: auto;
                    border-radius: 5px;
                }}
                .nav-links {{
                    display: flex;
                    gap: 15px;
                    margin-top: 20px;
                }}
                .nav-button {{
                    display: inline-block;
                    padding: 12px 24px;
                    background: #4CAF50;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    transition: background 0.3s;
                }}
                .nav-button:hover {{
                    background: #45a049;
                }}
                .nav-button.secondary {{
                    background: #2196F3;
                }}
                .nav-button.secondary:hover {{
                    background: #1976D2;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1> Library Analytics Dashboard</h1>
                    <p>Comprehensive overview of library operations and statistics</p>
                    <div class="nav-links">
                        <a href="/visualization/books-distribution" class="nav-button">Books Distribution</a>
                        <a href="/visualization/rentals-trend" class="nav-button">Rentals Trend</a>
                        <a href="/visualization/user-activity" class="nav-button">User Activity</a>
                        <a href="/analytics" class="nav-button secondary">Analytics API</a>
                        <a href="/docs" class="nav-button secondary">API Documentation</a>
                    </div>
                </div>

                <div class="stats-grid">
                    <div class="stat-card" style="border-top: 4px solid #4CAF50;">
                        <h3>Total Books</h3>
                        <div class="value">{total_books}</div>
                        <div class="subtext">Unique titles in library</div>
                    </div>

                    <div class="stat-card" style="border-top: 4px solid #2196F3;">
                        <h3>Total Users</h3>
                        <div class="value">{total_users}</div>
                        <div class="subtext">Registered users</div>
                    </div>

                    <div class="stat-card" style="border-top: 4px solid #FF9800;">
                        <h3>Total Rentals</h3>
                        <div class="value">{total_rentals}</div>
                        <div class="subtext">All-time rentals</div>
                    </div>

                    <div class="stat-card" style="border-top: 4px solid #9C27B0;">
                        <h3>Availability</h3>
                        <div class="value">{available_copies}/{total_copies}</div>
                        <div class="subtext">Available/Total copies</div>
                    </div>
                </div>

                <div class="charts-grid">
                    <div class="chart-container">
                        <h3> Books Distribution by Genre</h3>
                        <a href="/visualization/books-distribution">
                            <img src="/visualization/books-distribution" class="chart-image" alt="Books Distribution">
                        </a>
                    </div>

                    <div class="chart-container">
                        <h3> Rentals Trend (Last 30 Days)</h3>
                        <a href="/visualization/rentals-trend">
                            <img src="/visualization/rentals-trend?days=30" class="chart-image" alt="Rentals Trend">
                        </a>
                    </div>

                    <div class="chart-container">
                        <h3> Top Active Users</h3>
                        <a href="/visualization/user-activity">
                            <img src="/visualization/user-activity?top_n=10" class="chart-image" alt="User Activity">
                        </a>
                    </div>

                    <div class="chart-container">
                        <h3> Rental Status</h3>
                        <div style="padding: 20px;">
                            <div style="display: flex; justify-content: space-around; text-align: center;">
                                <div>
                                    <div style="font-size: 24px; color: #2196F3; font-weight: bold;">{active_rentals}</div>
                                    <div style="color: #666;">Active</div>
                                </div>
                                <div>
                                    <div style="font-size: 24px; color: #4CAF50; font-weight: bold;">{returned_rentals}</div>
                                    <div style="color: #666;">Returned</div>
                                </div>
                                <div>
                                    <div style="font-size: 24px; color: #F44336; font-weight: bold;">{overdue_rentals}</div>
                                    <div style="color: #666;">Overdue</div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <div style="text-align: center; color: #888; font-size: 14px; margin-top: 40px;">
                    <p>Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>Library Management System v1.0.0</p>
                </div>
            </div>
        </body>
    </html>
    """

    return HTMLResponse(content=html_content)