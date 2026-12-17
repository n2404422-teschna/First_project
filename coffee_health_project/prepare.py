import logging
import os
import sqlite3

import pandas as pd

# Крок 1: задаємо назви вхідного файлу, бази SQLite та таблиці
CSV_FILE = "synthetic_coffee_health_10000.csv"
DB_FILE = "coffee_health.db"
TABLE_NAME = "coffee_health"

# Крок 2: підключаємо запис логів у файл app.log, щоб бачити всі кроки та можливі помилки
logging.basicConfig(
    filename="app.log",
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("prepare")

# Крок 3: перевіряємо, чи є CSV-файл у папці, і читаємо його через pandas
if not os.path.exists(CSV_FILE):
    log.error("Файл %s не знайдено", CSV_FILE)
    print(f"Помилка: файл {CSV_FILE} не знайдено. Покладіть його в папку проєкту.")
    raise SystemExit(1)

df = pd.read_csv(CSV_FILE)
log.info("Прочитано рядків із CSV: %s", len(df))

# Крок 4: приводимо всі назви колонок до нижнього регістру без зайвих пробілів
df.columns = df.columns.str.strip().str.lower()

# Крок 5: переконуємося, що числові колонки мають числовий тип
number_columns = [
    "id",
    "age",
    "coffee_intake",
    "caffeine_mg",
    "sleep_hours",
    "bmi",
    "heart_rate",
    "physical_activity_hours",
    "smoking",
    "alcohol_consumption",
]
for col in number_columns:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# Крок 6: видаляємо повні дублікати, якщо раптом трапляться однакові рядки
before = len(df)
df = df.drop_duplicates()
log.info("Видалено дублікатів: %s", before - len(df))

# Крок 7: прибираємо рядки з порожніми або нереальними значеннями ключових чисел
before = len(df)
df = df.dropna(subset=["age", "coffee_intake", "caffeine_mg", "sleep_hours"])
df = df[
    (df["age"] >= 18) & (df["age"] <= 100)
    & (df["coffee_intake"] >= 0) & (df["coffee_intake"] <= 25)
    & (df["sleep_hours"] >= 0) & (df["sleep_hours"] <= 24)
]
log.info("Видалено рядків із помилковими значеннями: %s", before - len(df))

# Крок 8: заповнюємо порожні значення у health_issues словом 'None', щоб не втратити рядки
empty_health = int(df["health_issues"].isna().sum())
df["health_issues"] = df["health_issues"].fillna("None").astype(str).str.strip()
log.info("Заповнено порожніх значень у health_issues: %s", empty_health)

# Крок 9: додаємо нову колонку coffee_level та мітку джерела source
def get_coffee_level(cups: float) -> str:
    if cups <= 1.0:
        return "низьке"
    if cups <= 3.0:
        return "помірне"
    return "високе"

df["age"] = df["age"].astype(int)
df["coffee_level"] = df["coffee_intake"].apply(get_coffee_level)
df["source"] = "kaggle"

# Крок 10: зберігаємо очищену таблицю у базу даних SQLite
conn = sqlite3.connect(DB_FILE)
df.to_sql(TABLE_NAME, conn, if_exists="replace", index=False)
conn.close()

log.info("Збережено у базу %s рядків: %s", DB_FILE, len(df))
print("Готово! Записів у базі:", len(df))
print(df["coffee_level"].value_counts())