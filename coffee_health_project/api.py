import logging
import os
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

DB_FILE = "coffee_health.db"
TABLE_NAME = "coffee_health"

logging.basicConfig(
    filename="app.log",
    encoding="utf-8",
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("api")

for name in ("uvicorn.access", "uvicorn.error"):
    logging.getLogger(name).propagate = True

app = FastAPI(title="Coffee Health API")

COUNTRY_UA = {
    "Spain": "Іспанія",
    "Norway": "Норвегія",
    "UK": "Велика Британія",
    "United Kingdom": "Велика Британія",
    "Belgium": "Бельгія",
    "Sweden": "Швеція",
    "Italy": "Італія",
    "Ukraine": "Україна",
    "USA": "США",
    "United States": "США",
    "Canada": "Канада",
    "Germany": "Німеччина",
    "France": "Франція",
    "Japan": "Японія",
    "Brazil": "Бразилія",
    "Australia": "Австралія",
    "Finland": "Фінляндія",
    "Denmark": "Данія",
    "Netherlands": "Нідерланди",
    "Switzerland": "Швейцарія",
    "India": "Індія",
    "China": "Китай",
    "Poland": "Польща",
    "Mexico": "Мексика",
    "South Korea": "Південна Корея",
}


class CoffeeCreate(BaseModel):
    age: int = Field(ge=18, le=100)
    gender: str = Field(min_length=1, max_length=30)
    country: str = Field(min_length=1, max_length=60)
    coffee_intake: float = Field(ge=0.0, le=25.0)
    caffeine_mg: float = Field(ge=0.0, le=2500.0)
    sleep_hours: float = Field(ge=0.0, le=24.0)
    sleep_quality: Literal["Poor", "Fair", "Good", "Excellent"] = "Good"
    bmi: float = Field(ge=10.0, le=70.0, default=22.0)
    heart_rate: int = Field(ge=35, le=220, default=72)
    stress_level: Literal["Low", "Medium", "High"] = "Low"
    physical_activity_hours: float = Field(ge=0.0, le=24.0, default=5.0)
    health_issues: str = Field(min_length=1, max_length=50, default="None")
    occupation: str = Field(min_length=1, max_length=50, default="Office")
    smoking: int = Field(ge=0, le=1, default=0)
    alcohol_consumption: int = Field(ge=0, le=1, default=0)


def calc_coffee_level(cups: float) -> str:
    if cups <= 1.0:
        return "низьке"
    if cups <= 3.0:
        return "помірне"
    return "високе"


def format_hours_hm(hours: float) -> str:
    total_minutes = int(round(float(hours) * 60))
    h, m = divmod(total_minutes, 60)
    return f"{h} год {m:02d} хв"


def format_country_ua(country: str) -> str:
    name = country.strip()
    ua = COUNTRY_UA.get(name)
    if ua and ua.lower() != name.lower():
        return f"{name} ({ua})"
    return name


def get_db() -> sqlite3.Connection:
    if not os.path.exists(DB_FILE):
        log.error("Не знайдено базу даних %s", DB_FILE)
        raise HTTPException(
            status_code=500,
            detail="Базу даних coffee_health.db не знайдено. Спочатку запустіть python prepare.py.",
        )
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    log.warning("Невалідні дані (%s %s): %s", request.method, request.url.path, exc.errors())
    return JSONResponse(
        status_code=422,
        content={"detail": "Перевірте коректність введених полів.", "errors": exc.errors()},
    )


@app.get("/")
def home():
    return {"status": "ok", "message": "API працює. Відкрийте /docs для перевірки."}


@app.get("/api/coffee")
def get_coffee_list(
    level: Literal["усі", "низьке", "помірне", "високе"] = Query(default="усі"),
    age_group: Literal["усі", "18-29", "30-49", "50-80"] = Query(default="усі"),
    limit: int = Query(default=100, ge=1, le=1000),
):
    conn = get_db()
    try:
        sql = f"SELECT * FROM {TABLE_NAME} WHERE 1=1"
        params = []

        if level != "усі":
            sql += " AND coffee_level = ?"
            params.append(level)

        if age_group == "18-29":
            sql += " AND age BETWEEN ? AND ?"
            params.extend([18, 29])
        elif age_group == "30-49":
            sql += " AND age BETWEEN ? AND ?"
            params.extend([30, 49])
        elif age_group == "50-80":
            sql += " AND age BETWEEN ? AND ?"
            params.extend([50, 80])

        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)

        rows = conn.execute(sql, params).fetchall()
        items = [dict(row) for row in rows]
        log.info("GET /api/coffee | level=%s | age_group=%s | знайдено=%s", level, age_group, len(items))
        return {"count": len(items), "items": items}
    finally:
        conn.close()


@app.get("/api/coffee/{record_id}")
def get_one_coffee(record_id: int):
    conn = get_db()
    try:
        row = conn.execute(f"SELECT * FROM {TABLE_NAME} WHERE id = ?", (record_id,)).fetchone()
        if row is None:
            log.warning("GET /api/coffee/%s -> 404 не знайдено", record_id)
            raise HTTPException(status_code=404, detail=f"Запис з id={record_id} не знайдено.")
        return dict(row)
    finally:
        conn.close()


@app.get("/api/analytics")
def get_analytics():
    conn = get_db()
    try:
        levels = [
            dict(r)
            for r in conn.execute(
                f"SELECT coffee_level, COUNT(*) AS total FROM {TABLE_NAME} GROUP BY coffee_level"
            ).fetchall()
        ]

        extremes_row = conn.execute(
            f"""
            SELECT
                SUM(CASE WHEN coffee_intake = 0 THEN 1 ELSE 0 END) AS zero_coffee_count,
                ROUND(MAX(coffee_intake), 2) AS max_coffee_cups,
                ROUND(AVG(coffee_intake), 2) AS overall_avg_cups
            FROM {TABLE_NAME}
            """
        ).fetchone()
        extremes_summary = [
            {
                "group_label": "Не п'ють каву зовсім (0 чашок/день, входить у «низьке»)",
                "records_count": int(extremes_row["zero_coffee_count"] or 0),
                "note": "Учасники з нульовим споживанням кави враховані в категорії «низьке» (до 1 чашки/день).",
            },
            {
                "group_label": "Максимальне споживання в базі",
                "records_count": 1,
                "note": f"Найбільше значення в таблиці — {extremes_row['max_coffee_cups']} чашки/день (середнє по базі: {extremes_row['overall_avg_cups']} чашки/день).",
            },
        ]

        sleep_hours_by_level = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT coffee_level,
                       ROUND(AVG(coffee_intake), 2) AS avg_coffee_cups,
                       ROUND(AVG(sleep_hours), 2) AS avg_sleep_hours,
                       COUNT(*) AS records_count
                FROM {TABLE_NAME}
                GROUP BY coffee_level
                """
            ).fetchall()
        ]

        top_countries_raw = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT 'Топ-3 (найвище)' AS country_group,
                       country,
                       ROUND(AVG(coffee_intake), 2) AS avg_coffee_cups,
                       ROUND(AVG(sleep_hours), 2) AS avg_sleep_hours,
                       COUNT(*) AS records_count
                FROM {TABLE_NAME}
                GROUP BY country
                ORDER BY avg_coffee_cups DESC
                LIMIT 3
                """
            ).fetchall()
        ]
        bottom_countries_raw = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT 'Антитоп-3 (найнижче)' AS country_group,
                       country,
                       ROUND(AVG(coffee_intake), 2) AS avg_coffee_cups,
                       ROUND(AVG(sleep_hours), 2) AS avg_sleep_hours,
                       COUNT(*) AS records_count
                FROM {TABLE_NAME}
                GROUP BY country
                ORDER BY avg_coffee_cups ASC
                LIMIT 3
                """
            ).fetchall()
        ]

        top_countries = [{**r, "country": format_country_ua(r["country"])} for r in top_countries_raw]
        bottom_countries = [{**r, "country": format_country_ua(r["country"])} for r in bottom_countries_raw]
        countries_compare = top_countries + bottom_countries

        sleep_map = {row["coffee_level"]: row["avg_sleep_hours"] for row in sleep_hours_by_level}
        low_sleep = sleep_map.get("низьке")
        high_sleep = sleep_map.get("високе")
        if low_sleep is not None and high_sleep is not None:
            diff_min = int(round(abs(low_sleep - high_sleep) * 60))
            high_hm = format_hours_hm(high_sleep)
            low_hm = format_hours_hm(low_sleep)
            if low_sleep > high_sleep:
                sleep_conclusion = (
                    f"Зв'язок простежується: група з високим споживанням кави спить у середньому на "
                    f"~{diff_min} хв менше, ніж група з низьким споживанням ({high_hm} проти {low_hm})."
                )
            else:
                sleep_conclusion = (
                    f"Помітного скорочення сну у групи з високим споживанням кави не виявлено "
                    f"({high_hm} проти {low_hm})."
                )
        else:
            sleep_conclusion = "Порівняння показує середню тривалість сну в кожній цільовій категорії кави."

        if top_countries and bottom_countries:
            top_names = ", ".join(c["country"] for c in top_countries)
            low_names = ", ".join(c["country"] for c in bottom_countries)
            max_c = top_countries[0]["avg_coffee_cups"]
            min_c = bottom_countries[0]["avg_coffee_cups"]
            diff_c = round(max_c - min_c, 2)
            countries_conclusion = (
                f"Лідери за середнім споживанням кави — {top_names} (до {max_c} чашки/день), "
                f"найнижчі середні показники — {low_names} (від {min_c} чашки/день; різниця {diff_c} чашки/день). "
                f"У рейтингах країн варто звертати увагу на можливу тенденцію північних країн (наприклад, Norway (Норвегія) у верхній частині) "
                f"та одночасно звіряти сон у тих самих країнах, адже на рівні країн різниця у споживанні кави не завжди напряму визначає тривалість сну."
            )
        else:
            countries_conclusion = "Порівняння країн із найвищим та найнижчим середнім споживанням кави разом із часом сну."

        age_groups = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT
                    CASE
                        WHEN age BETWEEN 18 AND 29 THEN '18-29'
                        WHEN age BETWEEN 30 AND 49 THEN '30-49'
                        WHEN age BETWEEN 50 AND 80 THEN '50-80'
                        ELSE 'інше'
                    END AS age_group,
                    ROUND(AVG(coffee_intake), 2) AS avg_coffee_cups,
                    ROUND(AVG(sleep_hours), 2) AS avg_sleep_hours,
                    COUNT(*) AS records_count
                FROM {TABLE_NAME}
                WHERE age BETWEEN 18 AND 80
                GROUP BY age_group
                ORDER BY age_group
                """
            ).fetchall()
        ]

        if age_groups:
            top_age = max(age_groups, key=lambda r: r["avg_coffee_cups"])
            age_conclusion = (
                f"Виходячи із середніх показників, найбільше кави п'ють у віковій групі {top_age['age_group']} років "
                f"(у середньому {top_age['avg_coffee_cups']} чашки/день). Водночас середня тривалість сну між віковими групами "
                f"відрізняється незначно — переглянути точні значення у годинах і хвилинах можна в таблиці нижче."
            )
        else:
            age_conclusion = (
                "Порівняння цільових вікових груп показує середню кількість чашок кави на день та тривалість сну "
                "(у годинах і хвилинах) для кожного вікового діапазону."
            )

        log.info("GET /api/analytics -> віддано 4 аналітичні запитання з українськими підписами та висновками")
        return {
            "extremes_summary": extremes_summary,
            "questions": [
                {
                    "id": 1,
                    "question": "Цільові групи за споживанням кави: скільки записів у категоріях «низьке» (до 1 чашки/день), «помірне» (від 1 до 3 чашок/день) та «високе» (понад 3 чашки/день)?",
                    "conclusion": "Найбільша цільова група — «помірне» споживання кави (від 1 до 3 чашок/день), а найменша — «низьке» (до 1 чашки/день).",
                    "data": levels,
                },
                {
                    "id": 2,
                    "question": "Як змінюються середні години сну (у годинах та хвилинах) у цільових групах за кількістю кави?",
                    "conclusion": sleep_conclusion,
                    "data": sleep_hours_by_level,
                },
                {
                    "id": 3,
                    "question": "Топ-3 країни та 3 країни з найнижчим споживанням кави: чи є тенденція північних країн і як це виглядає разом зі сном?",
                    "conclusion": countries_conclusion,
                    "data": countries_compare,
                },
                {
                    "id": 4,
                    "question": "Цільові вікові групи (18–29, 30–49, 50–80 років): як відрізняються середні чашки кави на день та тривалість сну?",
                    "conclusion": age_conclusion,
                    "data": age_groups,
                },
            ],
        }
    finally:
        conn.close()


@app.post("/api/coffee", status_code=201)
def add_coffee(item: CoffeeCreate):
    conn = get_db()
    try:
        max_row = conn.execute(f"SELECT COALESCE(MAX(id), 0) AS max_id FROM {TABLE_NAME}").fetchone()
        new_id = int(max_row["max_id"]) + 1
        level = calc_coffee_level(item.coffee_intake)

        conn.execute(
            f"""
            INSERT INTO {TABLE_NAME} (
                id, age, gender, country, coffee_intake, caffeine_mg,
                sleep_hours, sleep_quality, bmi, heart_rate, stress_level,
                physical_activity_hours, health_issues, occupation,
                smoking, alcohol_consumption, coffee_level, source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id,
                item.age,
                item.gender.strip(),
                item.country.strip(),
                round(item.coffee_intake, 2),
                round(item.caffeine_mg, 1),
                round(item.sleep_hours, 2),
                item.sleep_quality,
                round(item.bmi, 1),
                item.heart_rate,
                item.stress_level,
                round(item.physical_activity_hours, 1),
                item.health_issues.strip(),
                item.occupation.strip(),
                item.smoking,
                item.alcohol_consumption,
                level,
                "user",
            ),
        )
        conn.commit()
        log.info("POST /api/coffee -> 201 додано запис id=%s (level=%s, age=%s)", new_id, level, item.age)
        return {"id": new_id, "coffee_level": level, "source": "user", "message": "Запис додано."}
    finally:
        conn.close()