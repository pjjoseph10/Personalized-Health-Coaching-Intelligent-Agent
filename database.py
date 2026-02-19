"""
database.py — SQLite setup and mock data seeding
Stores user profiles, daily health snapshots, and intervention history.
"""

import sqlite3
import random
from datetime import datetime, timedelta

DB_PATH = "health_coach.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # allows dict-like access
    return conn


def init_db():
    """Create tables if they don't exist and seed with mock data."""
    conn = get_connection()
    cursor = conn.cursor()

    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            age INTEGER,
            step_goal INTEGER DEFAULT 8000,
            sleep_goal_hours REAL DEFAULT 7.5,
            water_goal_glasses INTEGER DEFAULT 8
        )
    """)

    # Daily health snapshots (sensor data)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS health_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            steps INTEGER,
            sleep_hours REAL,
            water_glasses INTEGER,
            habit_streak INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Intervention history (actuator log)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interventions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            intervention_type TEXT,
            message TEXT,
            utility_score REAL,
            user_response TEXT DEFAULT 'pending',
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()

    # Seed mock users if empty
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        users = [
            (1, "Alice", 28, 8000, 7.5, 8),
            (2, "Bob", 35, 10000, 8.0, 8),
            (3, "Carol", 22, 6000, 7.0, 8),
        ]
        cursor.executemany(
            "INSERT INTO users VALUES (?, ?, ?, ?, ?, ?)", users
        )

        # Seed last 7 days of health snapshots for each user
        today = datetime.today()
        for user_id in [1, 2, 3]:
            for day_offset in range(7):
                date_str = (today - timedelta(days=day_offset)).strftime("%Y-%m-%d")
                cursor.execute("""
                    INSERT INTO health_snapshots
                    (user_id, date, steps, sleep_hours, water_glasses, habit_streak)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    user_id,
                    date_str,
                    random.randint(2000, 12000),
                    round(random.uniform(4.5, 9.0), 1),
                    random.randint(3, 10),
                    random.randint(0, 14),
                ))

        conn.commit()

    conn.close()
    print("[DB] Database initialized and seeded.")


def get_latest_health_data(user_id: int) -> dict:
    """Fetch the most recent health snapshot for a user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT u.name, u.step_goal, u.sleep_goal_hours, u.water_goal_glasses,
               h.steps, h.sleep_hours, h.water_glasses, h.habit_streak, h.date
        FROM health_snapshots h
        JOIN users u ON h.user_id = u.id
        WHERE h.user_id = ?
        ORDER BY h.date DESC
        LIMIT 1
    """, (user_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return {"error": f"No data found for user_id={user_id}"}
    return dict(row)


def log_intervention(user_id: int, intervention_type: str, message: str, utility_score: float):
    """Log a dispatched intervention to the database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO interventions (user_id, timestamp, intervention_type, message, utility_score)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, datetime.now().isoformat(), intervention_type, message, utility_score))
    conn.commit()
    conn.close()


def get_intervention_history(user_id: int, limit: int = 5) -> list:
    """Retrieve recent interventions for a user."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT timestamp, intervention_type, message, utility_score, user_response
        FROM interventions
        WHERE user_id = ?
        ORDER BY timestamp DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    init_db()
    print(get_latest_health_data(1))
