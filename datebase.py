import aiosqlite

DB_NAME = "database.db"

async def init_db():
    """Створення таблиці з колонкою name"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE,
                name TEXT,
                service TEXT,
                date TEXT,
                time TEXT,
                phone TEXT,
                event_id TEXT
            )
        """)
        await db.commit()


async def add_booking(user_id: int, name: str, service: str, date: str, time: str, phone: str, event_id: str):
    """Збереження нового запису з ім'ям в базу даних"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT OR REPLACE INTO bookings (user_id, name, service, date, time, phone, event_id)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (user_id, name, service, date, time, phone, event_id))
        await db.commit()


async def get_booking(user_id: int = None):
    """
    Отримання записів:
    - якщо вказано user_id — повертає запис конкретного користувача (dict)
    - якщо user_id не вказано (для адміна) — повертає список усіх записів (list of dict)
    """
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        if user_id is not None:
            async with db.execute("SELECT * FROM bookings WHERE user_id = ?", (user_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None
        else:
            async with db.execute("SELECT * FROM bookings") as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]


async def delete_booking(user_id: int):
    """Видалення запису з бази SQLite"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("DELETE FROM bookings WHERE user_id = ?", (user_id,))
        await db.commit()