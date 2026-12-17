import logging
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import pandas as pd
import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

log = logging.getLogger("streamlit")
if not log.handlers:
    handler = logging.FileHandler("app.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(name)s | %(levelname)s | %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.INFO)

COLUMN_LABELS = {
    "id": "ID",
    "age": "Вік",
    "gender": "Стать",
    "country": "Країна",
    "country_group": "Група в рейтингу",
    "group_label": "Показник / група",
    "note": "Пояснення",
    "coffee_intake": "Кава (чашок кави/день)",
    "caffeine_mg": "Кофеїн (мг/день)",
    "sleep_hours": "Сон (год)",
    "sleep_quality": "Якість сну",
    "bmi": "ІМТ",
    "heart_rate": "Пульс",
    "stress_level": "Рівень стресу",
    "physical_activity_hours": "Активність (год)",
    "health_issues": "Проблеми зі здоров'ям",
    "occupation": "Професія",
    "smoking": "Куріння",
    "alcohol_consumption": "Алкоголь",
    "coffee_level": "Цільова група (кава)",
    "source": "Джерело",
    "age_group": "Цільова вікова група",
    "total": "Кількість записів (людей)",
    "records_count": "Кількість записів (людей)",
    "avg_coffee_cups": "Сер. кава (чашок/день)",
    "avg_coffee_week": "Орієнтир (на тиждень)",
    "avg_sleep_hours": "Сер. сон (год)",
    "avg_sleep_hm": "Сер. сон (год і хв)",
}

COFFEE_LEVEL_LEGEND = (
    "**Цільові групи за споживанням кави:** "
    "**низьке** (до 1 чашки/день) · "
    "**помірне** (від 1 до 3 чашок/день) · "
    "**високе** (понад 3 чашки/день)."
)

LEVEL_TICK_LABELS = {
    "низьке": "низьке\n(до 1 чашки/день)",
    "помірне": "помірне\n(1–3 чашки/день)",
    "високе": "високе\n(понад 3 чашки/день)",
}


def format_hours_hm(hours: float) -> str:
    total_minutes = int(round(float(hours) * 60))
    h, m = divmod(total_minutes, 60)
    return f"{h} год {m:02d} хв"


def format_cups_week(cups_per_day: float) -> str:
    per_week = int(round(float(cups_per_day) * 7))
    return f"~{per_week} чашок/тиждень"


def prettify_df(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if "avg_coffee_cups" in df.columns:
        idx = list(df.columns).index("avg_coffee_cups") + 1
        df.insert(idx, "avg_coffee_week", df["avg_coffee_cups"].apply(format_cups_week))
    if "avg_sleep_hours" in df.columns:
        idx = list(df.columns).index("avg_sleep_hours") + 1
        df.insert(idx, "avg_sleep_hm", df["avg_sleep_hours"].apply(format_hours_hm))
    return df.rename(columns={c: COLUMN_LABELS.get(c, c) for c in df.columns})


def api_get(path: str, params: dict | None = None) -> dict:
    try:
        response = requests.get(f"{API_URL}{path}", params=params, timeout=5)
    except requests.exceptions.ConnectionError:
        log.error("Не вдалося підключитися до API за адресою %s", API_URL)
        st.error("Сервер API не запущено. Виконайте в терміналі: fastapi dev api.py")
        st.stop()
    except requests.exceptions.Timeout:
        log.error("Перевищено час очікування відповіді від API (%s)", path)
        st.error("Сервер API відповідає занадто довго. Спробуйте оновити сторінку.")
        st.stop()

    if response.status_code != 200:
        detail = response.json().get("detail", "Помилка під час отримання даних.")
        log.warning("API повернув %s для %s: %s", response.status_code, path, detail)
        st.error(f"Помилка API ({response.status_code}): {detail}")
        st.stop()

    return response.json()


def draw_bar(
    labels: list,
    values: list,
    title: str,
    x_label: str,
    y_label: str,
    color: str = "#0072B2",
    value_annotations: list[str] | None = None,
):
    fig, ax = plt.subplots(figsize=(9.0, 4.4))
    bars = ax.bar(labels, values, color=color, edgecolor="white", width=0.52)
    max_val = max(values) if values else 1
    ax.set_ylim(0, max_val * 1.28)
    ax.set_title(title, pad=10)
    ax.set_xlabel(x_label, labelpad=8)
    ax.set_ylabel(y_label)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for idx, (bar, v) in enumerate(zip(bars, values)):
        if value_annotations is not None:
            text = value_annotations[idx]
        elif isinstance(v, float):
            text = f"{v:.2f}"
        else:
            text = f"{v}"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max_val * 0.02,
            text,
            ha="center",
            va="bottom",
            fontsize=7.5,
        )
    plt.xticks(rotation=0)
    fig.subplots_adjust(bottom=0.18, top=0.88, left=0.12, right=0.97)
    st.pyplot(fig)
    plt.close(fig)


def draw_horizontal_compare(
    labels: list,
    values: list,
    sleep_hours_list: list,
    groups: list,
    title: str,
    x_label: str,
    y_label: str,
):
    fig, ax = plt.subplots(figsize=(9.0, 4.6))
    y_labels = list(reversed(labels))
    x_values = list(reversed(values))
    y_sleep = list(reversed(sleep_hours_list))
    y_groups = list(reversed(groups))
    colors = ["#0072B2" if "Топ-3" in g else "#E69F00" for g in y_groups]
    max_val = max(x_values) if x_values else 1
    bars = ax.barh(y_labels, x_values, color=colors, edgecolor="white", height=0.6)
    ax.set_xlim(0, max_val * 1.85)
    ax.set_title(title, pad=12)
    ax.set_xlabel(x_label)
    ax.set_ylabel(y_label)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for bar, v, s in zip(bars, x_values, y_sleep):
        hm = format_hours_hm(s)
        ax.text(
            bar.get_width() + max_val * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{v:.2f} чаш./день · сон {hm}",
            ha="left",
            va="center",
            fontsize=8.2,
        )
    legend_handles = [
        Patch(facecolor="#0072B2", label="Топ-3 (найвище)"),
        Patch(facecolor="#E69F00", label="Антитоп-3 (найнижче)"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.02),
        ncol=2,
        frameon=False,
        fontsize=8.5,
    )
    fig.subplots_adjust(bottom=0.14, top=0.80, left=0.22, right=0.97)
    st.pyplot(fig)
    plt.close(fig)


st.set_page_config(page_title="Global Coffee Health", layout="wide")
st.title("Global Coffee Health — Аналіз споживання кави")
st.caption("Дані з датасету Kaggle, очищені в prepare.py та доступні через FastAPI + Streamlit.")

tab_data, tab_analytics, tab_add = st.tabs(
    ["Дані та фільтри", "Аналітика (4 запитання)", "Додати запис"]
)

with tab_data:
    st.subheader("Фільтрація записів")
    col1, col2, col3 = st.columns(3)

    with col1:
        selected_level = st.selectbox(
            "Цільова група за споживанням кави (чашок кави на день)",
            options=["усі", "низьке", "помірне", "високе"],
        )
    with col2:
        selected_age = st.selectbox(
            "Цільова вікова група",
            options=["усі", "18-29", "30-49", "50-80"],
        )
    with col3:
        selected_limit = st.selectbox(
            "Кількість рядків для показу",
            options=[50, 100, 300, 500],
            index=1,
        )

    st.caption(COFFEE_LEVEL_LEGEND)

    result = api_get(
        "/api/coffee",
        params={"level": selected_level, "age_group": selected_age, "limit": selected_limit},
    )
    items = result.get("items", [])
    log.info("Перегляд таблиці: level=%s, age_group=%s, записів=%s", selected_level, selected_age, len(items))

    if not items:
        st.info("За вибраними фільтрами записів не знайдено. Спробуйте змінити категорію або вік.")
    else:
        st.write(f"Показано записів (людей у вибірці): **{len(items)}**")
        df_items = prettify_df(pd.DataFrame(items))
        st.dataframe(df_items, use_container_width=True, hide_index=True)

with tab_analytics:
    st.subheader("Відповіді на 4 аналітичні запитання")
    analytics = api_get("/api/analytics")
    questions = analytics.get("questions", [])
    extremes = analytics.get("extremes_summary", [])
    order_levels = ["низьке", "помірне", "високе"]

    for q in questions:
        st.markdown(f"### {q['id']}. {q['question']}")
        st.success(f"**Висновок:** {q['conclusion']}")

        q_df = pd.DataFrame(q["data"])
        if not q_df.empty:
            if "coffee_level" in q_df.columns:
                q_df["coffee_level"] = pd.Categorical(q_df["coffee_level"], categories=order_levels, ordered=True)
                q_df = q_df.sort_values("coffee_level")

            st.dataframe(prettify_df(q_df), use_container_width=True, hide_index=True)

            if "coffee_level" in q_df.columns:
                st.caption(COFFEE_LEVEL_LEGEND)

            if q["id"] == 2:
                st.caption(
                    "Примітка: розмір чашки не вказано, вважаємо, що це середня чашка; у датасеті 1 запис = 1 людина. "
                    "«Сер. сон (год і хв)» переводить десяткові години у звичний формат годин і хвилин, "
                    "а «Орієнтир (на тиждень)» показує орієнтовну кількість чашок за 7 днів."
                )
            elif q["id"] == 4:
                st.caption(
                    "Примітка: розмір чашки не вказано, вважаємо, що це середня чашка; у датасеті 1 запис = 1 людина. "
                    "«Орієнтир (на тиждень)» — приблизна кількість чашок за 7 днів, "
                    "а «Сер. сон (год і хв)» — середня тривалість сну у годинах і хвилинах."
                )
            elif "avg_coffee_cups" in q_df.columns:
                st.caption(
                    "Примітка: розмір чашки не вказано, вважаємо, що це середня чашка; у датасеті 1 запис = 1 людина. "
                    "«Орієнтир (на тиждень)» показує приблизну кількість чашок за 7 днів, "
                    "а «Сер. сон (год і хв)» — тривалість сну у годинах і хвилинах."
                )

            if q["id"] == 1:
                if {"coffee_level", "total"}.issubset(q_df.columns):
                    pretty_x = [LEVEL_TICK_LABELS.get(str(x), str(x)) for x in q_df["coffee_level"]]
                    draw_bar(
                        labels=pretty_x,
                        values=q_df["total"].tolist(),
                        title="Кількість записів (людей) за цільовими групами споживання кави",
                        x_label="Цільова група за кількістю чашок кави на день",
                        y_label="Кількість записів (людей)",
                        color="#0072B2",
                    )
                if extremes:
                    st.caption("Уточнення щодо крайніх значень (хто не п'є каву зовсім та максимум у базі):")
                    st.dataframe(prettify_df(pd.DataFrame(extremes)), use_container_width=True, hide_index=True)

            elif q["id"] == 2 and {"coffee_level", "avg_sleep_hours"}.issubset(q_df.columns):
                pretty_x = [LEVEL_TICK_LABELS.get(str(x), str(x)) for x in q_df["coffee_level"]]
                annotations = []
                for _, row in q_df.iterrows():
                    hm = format_hours_hm(row["avg_sleep_hours"])
                    cups_txt = f"{row['avg_coffee_cups']} чаш./день" if "avg_coffee_cups" in q_df.columns else ""
                    annotations.append(f"{row['avg_sleep_hours']} год ({hm})\n{cups_txt}".strip())
                draw_bar(
                    labels=pretty_x,
                    values=q_df["avg_sleep_hours"].tolist(),
                    title="Середній сон у цільових групах за кількістю кави",
                    x_label="Цільова група за споживанням кави",
                    y_label="Середній сон, год",
                    color="#009E73",
                    value_annotations=annotations,
                )

            elif q["id"] == 3 and {"country", "avg_coffee_cups", "country_group"}.issubset(q_df.columns):
                sleep_list = (
                    q_df["avg_sleep_hours"].tolist()
                    if "avg_sleep_hours" in q_df.columns
                    else [0.0] * len(q_df)
                )
                draw_horizontal_compare(
                    labels=q_df["country"].astype(str).tolist(),
                    values=q_df["avg_coffee_cups"].tolist(),
                    sleep_hours_list=sleep_list,
                    groups=q_df["country_group"].astype(str).tolist(),
                    title="Топ-3 та антитоп-3 країн: чашки кави на день і середній сон",
                    x_label="Середнє споживання, чашок кави на день",
                    y_label="Країна",
                )

            elif q["id"] == 4 and {"age_group", "avg_coffee_cups"}.issubset(q_df.columns):
                annotations = []
                for _, row in q_df.iterrows():
                    wk = format_cups_week(row["avg_coffee_cups"])
                    slp = format_hours_hm(row["avg_sleep_hours"]) if "avg_sleep_hours" in q_df.columns else ""
                    annotations.append(f"{row['avg_coffee_cups']} чаш./день ({wk})\nсон: {slp}")
                draw_bar(
                    labels=q_df["age_group"].astype(str).tolist(),
                    values=q_df["avg_coffee_cups"].tolist(),
                    title="Середнє споживання кави та сон у цільових вікових групах",
                    x_label="Цільова вікова група, років",
                    y_label="Середнє споживання, чашок кави на день",
                    color="#0072B2",
                    value_annotations=annotations,
                )

        st.divider()

with tab_add:
    st.subheader("Додати новий запис до бази")
    st.write("Цільова група (`низьке`, `помірне`, `високе`) визначиться автоматично за кількістю чашок кави на день.")
    st.caption(COFFEE_LEVEL_LEGEND)

    with st.form("add_coffee_form"):
        c1, c2 = st.columns(2)
        with c1:
            age = st.number_input("Вік (18–100)", min_value=18, max_value=100, value=30, step=1)
            gender = st.selectbox("Стать", options=["Female", "Male", "Other"])
            country = st.text_input("Країна", value="Ukraine")
            coffee_intake = st.number_input(
                "Чашок кави на день (0–25)", min_value=0.0, max_value=25.0, value=2.0, step=0.5
            )
            caffeine_mg = st.number_input(
                "Кофеїн на день, мг (0–2500)", min_value=0.0, max_value=2500.0, value=190.0, step=10.0
            )
            sleep_hours = st.number_input(
                "Годин сну (0–24)", min_value=0.0, max_value=24.0, value=7.5, step=0.5
            )
        with c2:
            sleep_quality = st.selectbox("Якість сну", options=["Poor", "Fair", "Good", "Excellent"], index=2)
            stress_level = st.selectbox("Рівень стресу", options=["Low", "Medium", "High"], index=0)
            bmi = st.number_input("ІМТ / BMI (10–70)", min_value=10.0, max_value=70.0, value=22.5, step=0.5)
            heart_rate = st.number_input("Пульс (35–220)", min_value=35, max_value=220, value=72, step=1)
            occupation = st.text_input("Професія / сфера", value="Office")
            health_issues = st.text_input("Проблеми зі здоров'ям", value="None")

        submitted = st.form_submit_button("Зберегти запис")

    if submitted:
        payload = {
            "age": int(age),
            "gender": gender,
            "country": country.strip(),
            "coffee_intake": float(coffee_intake),
            "caffeine_mg": float(caffeine_mg),
            "sleep_hours": float(sleep_hours),
            "sleep_quality": sleep_quality,
            "bmi": float(bmi),
            "heart_rate": int(heart_rate),
            "stress_level": stress_level,
            "physical_activity_hours": 5.0,
            "health_issues": health_issues.strip() or "None",
            "occupation": occupation.strip() or "Office",
            "smoking": 0,
            "alcohol_consumption": 0,
        }

        try:
            resp = requests.post(f"{API_URL}/api/coffee", json=payload, timeout=5)
            if resp.status_code == 201:
                created = resp.json()
                log.info("Успішно додано запис через форму: id=%s", created.get("id"))
                st.success(
                    f"Запис збережено! Присвоєно id={created['id']}, категорія: «{created['coffee_level']}»."
                )
            elif resp.status_code == 422:
                log.warning("Помилка валідації при додаванні запису: %s", resp.text)
                st.error("Перевірте заповнення полів — деякі значення не пройшли перевірку.")
            else:
                log.error("Помилка при збереженні запису (%s): %s", resp.status_code, resp.text)
                st.error(f"Не вдалося зберегти запис (код {resp.status_code}).")
        except requests.exceptions.ConnectionError:
            log.error("API недоступне під час відправки форми")
            st.error("Сервер API не запущено. Запустіть fastapi dev api.py.")