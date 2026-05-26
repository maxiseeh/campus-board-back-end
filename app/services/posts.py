import psycopg2
import psycopg2.extras
import os


def get_db():
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg2.connect(url)



def serialize_post(post: dict) -> dict:

    return {
        "id": post["id"],
        "title": post["title"],
        "description": post.get("content"),
        "category": post["category"],
        "authorName": post.get("username") or "Unknown",
        "contactInfo": None,
        "location": None,
        "eventDate": None,
        "createdAt": post["created_at"].isoformat(),
        "userId": post["user_id"],
    }


def fetch_post_stats() -> dict:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT category, COUNT(*)::int AS count FROM posts GROUP BY category")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    counts: dict[str, int] = {}
    total = 0
    for row in rows:
        counts[row["category"]] = row["count"]
        total += row["count"]

    return {
        "total": total,
        "studyGroups": counts.get("study_group", 0),
        "events": counts.get("event", 0),
        "lostFound": counts.get("lost_found", 0),
        "announcements": counts.get("announcement", 0),
    }


def fetch_recent_posts(limit: int = 5) -> list[dict]:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT p.*, u.username
        FROM posts p
        LEFT JOIN users u ON u.id = p.user_id
        ORDER BY p.created_at DESC
        LIMIT %s
        """,
        (limit,),
    )
    posts = cur.fetchall()
    cur.close()
    conn.close()
    return [serialize_post(dict(p)) for p in posts]


def fetch_all_posts(category: str | None = None, search: str | None = None) -> list[dict]:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    if category:
        cur.execute(
            """
            SELECT p.*, u.username
            FROM posts p
            LEFT JOIN users u ON u.id = p.user_id
            WHERE p.category = %s
            ORDER BY p.created_at DESC
            """,
            (category,),
        )
    else:
        cur.execute(
            """
            SELECT p.*, u.username
            FROM posts p
            LEFT JOIN users u ON u.id = p.user_id
            ORDER BY p.created_at DESC
            """
        )

    posts = [dict(p) for p in cur.fetchall()]
    cur.close()
    conn.close()

    if search:
        term = search.lower()
        posts = [
            p for p in posts
            if term in (p.get("title") or "").lower()
            or term in (p.get("content") or "").lower()
            or term in (p.get("username") or "").lower()
        ]

    return [serialize_post(p) for p in posts]


def fetch_post_by_id(post_id: int) -> dict | None:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        SELECT p.*, u.username
        FROM posts p
        LEFT JOIN users u ON u.id = p.user_id
        WHERE p.id = %s
        """,
        (post_id,),
    )
    post = cur.fetchone()
    cur.close()
    conn.close()
    return serialize_post(dict(post)) if post else None


def insert_post(user_id: int, username: str, data: dict) -> dict:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute(
        """
        INSERT INTO posts (title, content, category, user_id)
        VALUES (%s, %s, %s, %s)
        RETURNING *
        """,
        (
            data["title"],
            data.get("description") or "",
            data["category"],
            user_id,
        ),
    )
    post = dict(cur.fetchone())
    conn.commit()
    cur.close()
    conn.close()
    post["username"] = username
    return serialize_post(post)


def remove_post(post_id: int) -> dict | None:
    conn = get_db()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("SELECT user_id FROM posts WHERE id = %s", (post_id,))
    post = cur.fetchone()
    if not post:
        cur.close()
        conn.close()
        return None
    cur.execute("DELETE FROM posts WHERE id = %s", (post_id,))
    conn.commit()
    cur.close()
    conn.close()
    return dict(post)
