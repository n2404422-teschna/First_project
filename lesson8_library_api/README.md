# Library API

Навчальний проєкт бібліотеки на **FastAPI** зі збереженням даних у **SQLite**, логуванням у `api.log` та вебсторінкою `index.html`.

## Встановлення та запуск

1. Перейдіть у папку проєкту:
   ```bash
   cd lesson8_library_api
   ```

2. Створіть і активуйте віртуальне середовище:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```

3. Встановіть залежності:
   ```bash
   pip install -r requirements.txt
   ```

4. Запустіть сервер:
   ```bash
   fastapi dev main.py
   ```

5. Відкрийте у браузері:
   - Вебсторінка: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
   - Документація Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Ендпоінти

- `GET /` — головна сторінка (`index.html`)
- `GET /api/books` — список книжок (фільтри `?author=` та `?available=`)
- `GET /api/books/{book_id}` — одна книжка за ID (`404`, якщо не знайдено)
- `POST /api/books` — додати книжку (`201`)
- `PUT /api/books/{book_id}` — повністю оновити книжку (`404`, якщо не знайдено)
- `PATCH /api/books/{book_id}/borrow` — взяти книжку (`409`, якщо вже взята; `404`, якщо не знайдено)
- `PATCH /api/books/{book_id}/return` — повернути книжку (`409`, якщо вже вільна; `404`, якщо не знайдено)
- `DELETE /api/books/{book_id}` — видалити книжку (`204`, якщо не знайдено)