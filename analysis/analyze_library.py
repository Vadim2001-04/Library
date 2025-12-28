import pandas as pd
from sqlalchemy import create_engine
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)

df_users = pd.read_sql("SELECT * FROM users", engine)
df_books = pd.read_sql("SELECT * FROM books", engine)
df_rentals = pd.read_sql("SELECT * FROM rentals", engine)

print(" Данные загружены:")
print(f"  Пользователи: {len(df_users)}")
print(f"  Книги: {len(df_books)}")
print(f"  Аренды: {len(df_rentals)}")