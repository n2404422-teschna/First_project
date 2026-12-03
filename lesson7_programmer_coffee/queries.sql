-- 1. Питання: Які записи за дні, коли програміст спав менше 6 годин і випив 4 або більше чашок кави?
-- Результат: 3 записи — id 5 (day_id 5, сон 5.0 год, 6 чашок кави, 210 рядків), id 8 (day_id 1, сон 4.0 год, 5 чашок, 195 рядків), id 10 (day_id 5, сон 5.5 год, 4 чашки, 120 рядків).
SELECT id, day_id, hours_slept, coffee_cups, lines_of_code
FROM work_logs
WHERE hours_slept < 6.0 AND coffee_cups >= 4
ORDER BY coffee_cups DESC;

-- 2. Питання: Які 3 записи мають найбільше написаних рядків коду?
-- Результат: топ-3 записи — id 5 (day_id 5, 210 рядків, 6 чашок), id 8 (day_id 1, 195 рядків, 5 чашок), id 2 (day_id 2, 185 рядків, 4 чашки).
SELECT id, day_id, lines_of_code, coffee_cups
FROM work_logs
ORDER BY lines_of_code DESC
LIMIT 3;

-- 3. Питання: Які дні у довіднику позначені як вихідні?
-- Результат: 2 дні — Saturday (id 6) та Sunday (id 7).
SELECT id, day_name, is_weekend
FROM days
WHERE is_weekend = 1;

-- 4. Питання (INNER JOIN): Як виглядають усі записи спостережень разом із назвою дня тижня?
-- Результат: виведено 10 записів із назвами днів тижня — наприклад, Monday (7.5 год сну, 2 чашки кави, 140 рядків коду) та Friday (5.0 год сну, 6 чашок кави, 210 рядків коду).
SELECT d.day_name, w.hours_slept, w.coffee_cups, w.lines_of_code
FROM work_logs AS w
JOIN days AS d ON d.id = w.day_id
ORDER BY w.id;

-- 5. Питання (LEFT JOIN): Які дні тижня ще не мають жодного запису в work_logs?
-- Результат: 0 рядків — усі 7 днів тижня з довідника days уже мають записи в work_logs.
SELECT d.day_name
FROM days AS d
LEFT JOIN work_logs AS w ON w.day_id = d.id
WHERE w.day_id IS NULL;

-- 6. Питання (GROUP BY): Який середній сон, скільки всього кави та рядків коду по кожному дню?
-- Результат: 7 груп по днях тижня; найбільше кави у Friday (10 чашок, середній сон 5.3 год, 330 рядків коду), а по коду лідирують Monday та Tuesday (по 335 рядків).
SELECT d.day_name,
       COUNT(w.id) AS logs_count,
       ROUND(AVG(w.hours_slept), 1) AS avg_sleep,
       SUM(w.coffee_cups) AS total_coffee,
       SUM(w.lines_of_code) AS total_code
FROM days AS d
JOIN work_logs AS w ON w.day_id = d.id
GROUP BY d.day_name
ORDER BY total_coffee DESC;

-- 7. Питання (GROUP BY + HAVING): У яких днях сумарно випито 5 або більше чашок кави?
-- Результат: 3 дні — Friday (10 чашок кави), Monday (7 чашок) та Tuesday (6 чашок).
SELECT d.day_name,
       SUM(w.coffee_cups) AS total_coffee
FROM days AS d
JOIN work_logs AS w ON w.day_id = d.id
GROUP BY d.day_name
HAVING total_coffee >= 5
ORDER BY total_coffee DESC;