import logging
import sqlite3
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

file_handler = logging.FileHandler("api.log", encoding="utf-8")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    handlers=[file_handler],
    force=True,
)
logging.getLogger("uvicorn.access").addHandler(file_handler)
logging.getLogger("watchfiles").setLevel(logging.WARNING)
log = logging.getLogger("library")

DB_FILE = "library.db"

conn = sqlite3.connect(DB_FILE)
conn.execute("""
    CREATE TABLE IF NOT EXISTS books (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        title     TEXT    NOT NULL,
        author    TEXT    NOT NULL,
        year      INTEGER NOT NULL,
        available INTEGER NOT NULL DEFAULT 1
    )
""")
conn.commit()
conn.close()


def get_db():
    db = sqlite3.connect(DB_FILE, check_same_thread=False)
    db.row_factory = sqlite3.Row
    try:
        yield db
    except sqlite3.Error:
        log.exception("Помилка бази даних")
        raise
    finally:
        db.close()


class BookIn(BaseModel):
    title: str = Field(min_length=1)
    author: str = Field(min_length=1)
    year: int = Field(ge=1450, le=date.today().year)
    available: bool = True


class Book(BookIn):
    id: int


app = FastAPI(title="Бібліотека")

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    log.warning("Невалідні дані (%s %s): %s", request.method, request.url.path, exc.errors())
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": exc.errors()},
    )

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent / "index.html")


@app.get("/api/books")
def list_books(
    author: str | None = None,
    available: bool | None = None,
    db: sqlite3.Connection = Depends(get_db),
) -> list[Book]:
    sql = "SELECT * FROM books WHERE 1=1"
    params: list[object] = []

    if author:
        sql += " AND author = ?"
        params.append(author)

    if available is not None:
        sql += " AND available = ?"
        params.append(int(available))

    rows = db.execute(sql, params).fetchall()
    return [Book(**dict(row)) for row in rows]


@app.post("/api/books", status_code=201)
def add_book(book: BookIn, db: sqlite3.Connection = Depends(get_db)) -> Book:
    cur = db.execute(
        "INSERT INTO books (title, author, year, available) VALUES (?, ?, ?, ?)",
        (book.title, book.author, book.year, book.available),
    )
    db.commit()
    log.info("Додано книжку %s: %s", cur.lastrowid, book.title)
    return Book(id=cur.lastrowid, **book.model_dump())


@app.get("/api/books/{book_id}")
def get_book(book_id: int, db: sqlite3.Connection = Depends(get_db)) -> Book:
    row = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if row is None:
        log.warning("Книжку %s не знайдено", book_id)
        raise HTTPException(status_code=404, detail="Книжку не знайдено")
    return Book(**dict(row))


@app.patch("/api/books/{book_id}/borrow")
def borrow_book(book_id: int, db: sqlite3.Connection = Depends(get_db)) -> Book:
    book = get_book(book_id, db)
    if not book.available:
        log.warning("Книжку %s вже взяли", book_id)
        raise HTTPException(status_code=409, detail="Книжку вже взяли")
    db.execute("UPDATE books SET available = 0 WHERE id = ?", (book_id,))
    db.commit()
    log.info("Книжку %s взяли", book_id)
    book.available = False
    return book

@app.patch("/api/books/{book_id}/return")
def return_book(book_id: int, db: sqlite3.Connection = Depends(get_db)) -> Book:
    book = get_book(book_id, db)
    if book.available:
        log.warning("Книжку %s вже повернуто", book_id)
        raise HTTPException(status_code=409, detail="Книжку вже повернуто")
    db.execute("UPDATE books SET available = 1 WHERE id = ?", (book_id,))
    db.commit()
    log.info("Книжку %s повернули", book_id)
    book.available = True
    return book


@app.put("/api/books/{book_id}")
def update_book(book_id: int, book: BookIn, db: sqlite3.Connection = Depends(get_db)) -> Book:
    get_book(book_id, db)
    db.execute(
        "UPDATE books SET title = ?, author = ?, year = ?, available = ? WHERE id = ?",
        (book.title, book.author, book.year, book.available, book_id),
    )
    db.commit()
    log.info("Змінено книжку %s", book_id)
    return Book(id=book_id, **book.model_dump())


@app.delete("/api/books/{book_id}", status_code=204)
def delete_book(book_id: int, db: sqlite3.Connection = Depends(get_db)):
    get_book(book_id, db)
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    log.info("Видалено книжку %s", book_id)