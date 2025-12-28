"""
# Data Analysis Notebook for Library Project

This notebook demonstrates data analysis and visualization capabilities
for the library management system.

## Setup and Imports
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sqlalchemy import create_engine
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")

engine = create_engine('sqlite:///../library.db')

"""
## 1. Load Data from Database
"""

books_query = "SELECT * FROM books"
books_df = pd.read_sql(books_query, engine)
print(f"Loaded {len(books_df)} books")
print(books_df.head())

users_query = "SELECT * FROM users"
users_df = pd.read_sql(users_query, engine)
print(f"\nLoaded {len(users_df)} users")
print(users_df.head())

rentals_query = "SELECT * FROM rentals"
rentals_df = pd.read_sql(rentals_query, engine)
print(f"\nLoaded {len(rentals_df)} rentals")
print(rentals_df.head())

"""
## 2. Basic Statistics
"""

print("=== BOOKS STATISTICS ===")
print(f"Total books: {len(books_df)}")
print(f"Total copies: {books_df['total_copies'].sum()}")
print(f"Available copies: {books_df['available_copies'].sum()}")
print(f"Average copies per book: {books_df['total_copies'].mean():.2f}")
print(f"Most common genre: {books_df['genre'].mode()[0] if not books_df['genre'].mode().empty else 'N/A'}")

print("\n=== USERS STATISTICS ===")
print(f"Total users: {len(users_df)}")
print(f"Active users: {users_df['is_active'].sum()}")
print(f"Superusers: {users_df['is_superuser'].sum()}")
print(f"Average rentals per user: {len(rentals_df) / len(users_df) if len(users_df) > 0 else 0:.2f}")

print("\n=== RENTALS STATISTICS ===")
print(f"Total rentals: {len(rentals_df)}")
print(f"Active rentals: {(rentals_df['status'] == 'active').sum()}")
print(f"Returned rentals: {(rentals_df['status'] == 'returned').sum()}")
print(f"Overdue rentals: {(rentals_df['status'] == 'overdue').sum()}")
print(
    f"Average rental duration: {((pd.to_datetime(rentals_df['return_date']) - pd.to_datetime(rentals_df['rental_date'])).dt.days.mean() if 'return_date' in rentals_df.columns and not rentals_df['return_date'].isnull().all() else 0):.1f} days")

"""
## 3. Data Visualization
"""

fig, axes = plt.subplots(2, 3, figsize=(18, 12))
fig.suptitle('Library Management System - Data Analysis Dashboard', fontsize=16, fontweight='bold')

if 'genre' in books_df.columns and not books_df['genre'].isnull().all():
    genre_counts = books_df['genre'].value_counts().head(10)
    axes[0, 0].bar(genre_counts.index, genre_counts.values)
    axes[0, 0].set_title('Top 10 Genres')
    axes[0, 0].set_xlabel('Genre')
    axes[0, 0].set_ylabel('Number of Books')
    axes[0, 0].tick_params(axis='x', rotation=45)
else:
    axes[0, 0].text(0.5, 0.5, 'No genre data available',
                    horizontalalignment='center', verticalalignment='center')
    axes[0, 0].set_title('Genres (No Data)')

availability_data = {
    'Available': books_df['available_copies'].sum(),
    'Rented': books_df['total_copies'].sum() - books_df['available_copies'].sum()
}
axes[0, 1].pie(availability_data.values(), labels=availability_data.keys(), autopct='%1.1f%%')
axes[0, 1].set_title('Book Copies Availability')

if 'created_at' in users_df.columns:
    users_df['created_date'] = pd.to_datetime(users_df['created_at']).dt.date
    daily_registrations = users_df.groupby('created_date').size()
    axes[0, 2].plot(daily_registrations.index, daily_registrations.values, marker='o')
    axes[0, 2].set_title('User Registrations Over Time')
    axes[0, 2].set_xlabel('Date')
    axes[0, 2].set_ylabel('New Users')
    axes[0, 2].tick_params(axis='x', rotation=45)
else:
    axes[0, 2].text(0.5, 0.5, 'No user registration data',
                    horizontalalignment='center', verticalalignment='center')
    axes[0, 2].set_title('User Registrations (No Data)')

if 'status' in rentals_df.columns:
    status_counts = rentals_df['status'].value_counts()
    colors = {'active': 'blue', 'returned': 'green', 'overdue': 'red'}
    status_colors = [colors.get(status, 'gray') for status in status_counts.index]
    axes[1, 0].bar(status_counts.index, status_counts.values, color=status_colors)
    axes[1, 0].set_title('Rental Status Distribution')
    axes[1, 0].set_xlabel('Status')
    axes[1, 0].set_ylabel('Count')

    for i, v in enumerate(status_counts.values):
        axes[1, 0].text(i, v + 0.5, str(v), ha='center')
else:
    axes[1, 0].text(0.5, 0.5, 'No rental status data',
                    horizontalalignment='center', verticalalignment='center')
    axes[1, 0].set_title('Rental Status (No Data)')

if 'rental_date' in rentals_df.columns:
    rentals_df['rental_month'] = pd.to_datetime(rentals_df['rental_date']).dt.to_period('M')
    monthly_rentals = rentals_df.groupby('rental_month').size()
    axes[1, 1].plot(range(len(monthly_rentals)), monthly_rentals.values, marker='s', linewidth=2)
    axes[1, 1].set_title('Monthly Rentals Trend')
    axes[1, 1].set_xlabel('Month')
    axes[1, 1].set_ylabel('Number of Rentals')
    axes[1, 1].set_xticks(range(len(monthly_rentals)))
    axes[1, 1].set_xticklabels([str(month) for month in monthly_rentals.index], rotation=45)
else:
    axes[1, 1].text(0.5, 0.5, 'No rental date data',
                    horizontalalignment='center', verticalalignment='center')
    axes[1, 1].set_title('Monthly Trend (No Data)')

if not rentals_df.empty and not books_df.empty:
    merged_df = pd.merge(rentals_df, books_df, left_on='book_id', right_on='id', how='left')
    top_books = merged_df['title'].value_counts().head(10)
    axes[1, 2].barh(range(len(top_books)), top_books.values)
    axes[1, 2].set_yticks(range(len(top_books)))
    axes[1, 2].set_yticklabels(top_books.index)
    axes[1, 2].set_title('Top 10 Most Rented Books')
    axes[1, 2].set_xlabel('Number of Rentals')
    axes[1, 2].invert_yaxis()  # Highest on top
else:
    axes[1, 2].text(0.5, 0.5, 'No rental/book merge data',
                    horizontalalignment='center', verticalalignment='center')
    axes[1, 2].set_title('Top Books (No Data)')

plt.tight_layout()
plt.subplots_adjust(top=0.92)
plt.show()

"""
## 4. Advanced Analysis
"""

print("=== ADVANCED ANALYSIS ===")

if not rentals_df.empty and not users_df.empty:
    user_rental_counts = rentals_df['user_id'].value_counts()
    user_engagement = pd.DataFrame({
        'user_id': user_rental_counts.index,
        'rental_count': user_rental_counts.values
    })

    user_engagement = pd.merge(user_engagement, users_df, left_on='user_id', right_on='id', how='left')

    print("\n1. User Engagement Analysis:")
    print(
        f"   - Most active user: {user_engagement.loc[user_engagement['rental_count'].idxmax(), 'username']} ({user_engagement['rental_count'].max()} rentals)")
    print(f"   - Average rentals per user: {user_engagement['rental_count'].mean():.2f}")
    print(f"   - Median rentals per user: {user_engagement['rental_count'].median():.2f}")

    engagement_segments = pd.cut(user_engagement['rental_count'],
                                 bins=[0, 1, 5, 10, float('inf')],
                                 labels=['Casual (0-1)', 'Regular (2-5)', 'Active (6-10)', 'Super (10+)'])
    segment_counts = engagement_segments.value_counts()
    print(f"   - User segments: {dict(segment_counts)}")

if not books_df.empty:
    if not rentals_df.empty:
        book_popularity = rentals_df['book_id'].value_counts()
        books_df['popularity'] = books_df['id'].map(book_popularity).fillna(0)
    else:
        books_df['popularity'] = 0

    books_df['utilization_rate'] = (books_df['total_copies'] - books_df['available_copies']) / books_df[
        'total_copies'] * 100
    books_df['utilization_rate'] = books_df['utilization_rate'].fillna(0)

    print("\n2. Book Utilization Analysis:")
    print(f"   - Average utilization rate: {books_df['utilization_rate'].mean():.1f}%")
    print(
        f"   - Most utilized book: {books_df.loc[books_df['utilization_rate'].idxmax(), 'title']} ({books_df['utilization_rate'].max():.1f}%)")

    if 'popularity' in books_df.columns:
        underutilized = books_df[(books_df['available_copies'] > 0) & (books_df['popularity'] == 0)]
        print(f"   - Underutilized books (available but never rented): {len(underutilized)}")

if 'rental_date' in rentals_df.columns and 'return_date' in rentals_df.columns:
    returned_rentals = rentals_df[rentals_df['status'] == 'returned'].copy()

    if not returned_rentals.empty:
        returned_rentals['rental_date'] = pd.to_datetime(returned_rentals['rental_date'])
        returned_rentals['return_date'] = pd.to_datetime(returned_rentals['return_date'])
        returned_rentals['rental_duration'] = (
                    returned_rentals['return_date'] - returned_rentals['rental_date']).dt.days

        print("\n3. Rental Duration Analysis (Returned Books Only):")
        print(f"   - Average rental duration: {returned_rentals['rental_duration'].mean():.1f} days")
        print(f"   - Median rental duration: {returned_rentals['rental_duration'].median():.1f} days")
        print(f"   - Shortest rental: {returned_rentals['rental_duration'].min():.1f} days")
        print(f"   - Longest rental: {returned_rentals['rental_duration'].max():.1f} days")

        duration_bins = pd.cut(returned_rentals['rental_duration'],
                               bins=[0, 7, 14, 30, 60, float('inf')],
                               labels=['<1 week', '1-2 weeks', '2-4 weeks', '1-2 months', '>2 months'])
        print(f"   - Duration distribution: {dict(duration_bins.value_counts())}")

"""
## 5. Predictive Insights
"""

print("\n=== PREDICTIVE INSIGHTS ===")

if 'rental_date' in rentals_df.columns:
    rentals_df['rental_date'] = pd.to_datetime(rentals_df['rental_date'])
    rentals_df['rental_day'] = rentals_df['rental_date'].dt.day_name()

    peak_days = rentals_df['rental_day'].value_counts()
    print(f"1. Peak rental days: {peak_days.idxmax()} ({peak_days.max()} rentals)")
    print(f"   Day distribution: {dict(peak_days)}")

if 'return_date' in rentals_df.columns and 'due_date' in rentals_df.columns:
    returned_rentals = rentals_df[rentals_df['status'] == 'returned'].copy()
    if not returned_rentals.empty:
        returned_rentals['return_date'] = pd.to_datetime(returned_rentals['return_date'])
        returned_rentals['due_date'] = pd.to_datetime(returned_rentals['due_date'])
        returned_rentals['days_early_late'] = (returned_rentals['due_date'] - returned_rentals['return_date']).dt.days

        on_time = (returned_rentals['days_early_late'] == 0).sum()
        early = (returned_rentals['days_early_late'] > 0).sum()
        late = (returned_rentals['days_early_late'] < 0).sum()

        print(f"\n2. Return Patterns:")
        print(f"   - On time returns: {on_time} ({on_time / len(returned_rentals) * 100:.1f}%)")
        print(f"   - Early returns: {early} ({early / len(returned_rentals) * 100:.1f}%)")
        print(f"   - Late returns: {late} ({late / len(returned_rentals) * 100:.1f}%)")

        if late > 0:
            avg_late_days = abs(returned_rentals[returned_rentals['days_early_late'] < 0]['days_early_late']).mean()
            print(f"   - Average days late: {avg_late_days:.1f} days")

"""
## 6. Recommendations
"""

print("\n=== RECOMMENDATIONS ===")

recommendations = []

if not books_df.empty:
    if 'genre' in books_df.columns:
        popular_genres = books_df['genre'].value_counts().head(3)
        if not popular_genres.empty:
            recommendations.append(f"1. Stock more books in popular genres: {', '.join(popular_genres.index.tolist())}")

    low_availability = books_df[books_df['available_copies'] == 0]
    if len(low_availability) > 0:
        recommendations.append(
            f"2. Consider purchasing more copies of {len(low_availability)} books that are currently unavailable")

    if 'popularity' in books_df.columns:
        never_rented = books_df[books_df['popularity'] == 0]
        if len(never_rented) > 0:
            recommendations.append(
                f"3. {len(never_rented)} books have never been rented - consider promotions or relocation")

if 'user_engagement' in locals():
    low_engagement = user_engagement[user_engagement['rental_count'] == 0]
    if len(low_engagement) > 0:
        recommendations.append(
            f"4. {len(low_engagement)} users have never rented a book - consider engagement campaigns")

if 'returned_rentals' in locals() and len(returned_rentals) > 0:
    late_returns_pct = (returned_rentals['days_early_late'] < 0).sum() / len(returned_rentals) * 100
    if late_returns_pct > 10:  # More than 10% late returns
        recommendations.append(
            f"5. {late_returns_pct:.1f}% of returns are late - consider reminder system or policy review")

if recommendations:
    for i, rec in enumerate(recommendations, 1):
        print(f"{rec}")
else:
    print("No specific recommendations based on current data.")

"""
## 7. Export Analysis Results
"""

summary_data = {
    'Metric': [
        'Total Books',
        'Total Users',
        'Total Rentals',
        'Book Utilization Rate',
        'Average Rental Duration',
        'On-time Returns Rate'
    ],
    'Value': [
        len(books_df),
        len(users_df),
        len(rentals_df),
        f"{books_df['utilization_rate'].mean():.1f}%" if not books_df.empty else 'N/A',
        f"{returned_rentals['rental_duration'].mean():.1f} days" if 'returned_rentals' in locals() and len(
            returned_rentals) > 0 else 'N/A',
        f"{on_time / len(returned_rentals) * 100:.1f}%" if 'returned_rentals' in locals() and len(
            returned_rentals) > 0 else 'N/A'
    ]
}

summary_df = pd.DataFrame(summary_data)
print("\n=== SUMMARY ===")
print(summary_df.to_string(index=False))

summary_df.to_csv('library_analysis_summary.csv', index=False)
print("\nAnalysis summary exported to 'library_analysis_summary.csv'")

if 'detailed_analysis' in locals():
    detailed_analysis.to_csv('library_detailed_analysis.csv', index=False)
    print("Detailed analysis exported to 'library_detailed_analysis.csv'")

print("\n=== ANALYSIS COMPLETE ===")
print(f"Analysis completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")