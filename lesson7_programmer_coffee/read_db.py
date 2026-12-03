import sqlite3
import pandas as pd

# Підключаємося до бази даних my_app.db у цій самій папці
conn = sqlite3.connect("my_app.db")

# Запит 1: вибірка записів, де сон менший за вказане значення, а кави не менше за поріг
query_1 = """
SELECT d.day_name, w.hours_slept, w.coffee_cups, w.lines_of_code
FROM work_logs AS w
JOIN days AS d ON d.id = w.day_id
WHERE w.hours_slept < ? AND w.coffee_cups >= ?
ORDER BY w.coffee_cups DESC;
"""
df_intense = pd.read_sql_query(query_1, conn, params=(6.0, 4))
print("--- Дні з коротким сном (< 6.0 год) та великою кількістю кави (>= 4 чашки) ---")
print(df_intense)
print()

# Запит 2: зведення за днями тижня з фільтром за мінімальною сумою кави
query_2 = """
SELECT d.day_name,
       COUNT(w.id) AS logs_count,
       ROUND(AVG(w.hours_slept), 1) AS avg_sleep,
       SUM(w.coffee_cups) AS total_coffee,
       SUM(w.lines_of_code) AS total_code
FROM days AS d
JOIN work_logs AS w ON w.day_id = d.id
GROUP BY d.day_name
HAVING total_coffee >= ?
ORDER BY total_coffee DESC;
"""
df_summary = pd.read_sql_query(query_2, conn, params=(5,))
print("--- Дні тижня, де сумарно випито 5 або більше чашок кави ---")
print(df_summary)

conn.close()