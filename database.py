import os
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.environ["DATABASE_URL"]


def get_db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS problems (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                solved BOOLEAN NOT NULL DEFAULT FALSE
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)

        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id) ON DELETE CASCADE")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_problems_user_id ON problems(user_id)")
        
        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS difficulty TEXT NOT NULL DEFAULT 'Medium'")
        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS link TEXT NOT NULL DEFAULT ''")
        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS notes TEXT NOT NULL DEFAULT ''")

        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS review_stage INTEGER NOT NULL DEFAULT 0")
        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS next_review DATE")
        conn.execute("ALTER TABLE problems ADD COLUMN IF NOT EXISTS last_reviewed DATE")
        # Solved problems from before the scheduler existed become due today
        conn.execute("UPDATE problems SET next_review = CURRENT_DATE WHERE solved AND next_review IS NULL")

        count = conn.execute("SELECT COUNT(*) AS n FROM problems").fetchone()["n"]
        if count == 0:
            with conn.cursor() as cur:
                cur.executemany(
                    "INSERT INTO problems (title, topic, solved, difficulty) VALUES (%s, %s, %s, %s)",
                    [
                        ("Two Sum", "Arrays", True, "Easy"),
                        ("Valid Parentheses", "Stack", False, "Easy"),
                        ("Maximum Subarray", "Arrays", False, "Medium"),
                        ("Binary Search", "Searching", True, "Easy"),
                    ],
                )
        conn.execute("""
            CREATE TABLE IF NOT EXISTS activity (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                day DATE NOT NULL DEFAULT CURRENT_DATE,
                kind TEXT NOT NULL
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_activity_user_day ON activity(user_id, day)")

def seed_sample_problems(conn, user_id: int):
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO problems (title, topic, solved, difficulty, user_id) VALUES (%s, %s, %s, %s, %s)",
            [
                ("Two Sum", "Arrays", True, "Easy", user_id),
                ("Valid Parentheses", "Stack", False, "Easy", user_id),
                ("Maximum Subarray", "Arrays", False, "Medium", user_id),
                ("Binary Search", "Searching", True, "Easy", user_id),
            ],
        )
    conn.execute(
        "UPDATE problems SET next_review = CURRENT_DATE WHERE user_id = %s AND solved",
        (user_id,),
    )