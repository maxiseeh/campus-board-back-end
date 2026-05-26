import psycopg2
import psycopg2.extras
import os
from werkzeug.security import generate_password_hash, check_password_hash


def get_db():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg2.connect(url)


def create_user(username: str, email: str, password: str) -> dict | None:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cur.execute(
        "SELECT id FROM users WHERE email = %s OR username = %s",
        (email, username),
    )
    if cur.fetchone():
        cur.close()
        conn.close()
        return None

    password_hash = generate_password_hash(password)
    cur.execute(
        "INSERT INTO users (username, email, password) VALUES (%s, %s, %s) RETURNING id, username, email",
        (username, email, password_hash),
    )
    user = dict(cur.fetchone())
    conn.commit()
    cur.close()
    conn.close()
    return user


def authenticate_user(email: str, password: str) -> dict | None:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not check_password_hash(user["password"], password):
        return None

    return {"id": user["id"], "username": user["username"], "email": user["email"]}


def get_user_by_id(user_id: int) -> dict | None:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT id, username, email FROM users WHERE id = %s", (user_id,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    return dict(user) if user else None
