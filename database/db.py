import json
import logging
from typing import Any, Dict, List, Optional

import aiosqlite

from config import DB_PATH


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id   INTEGER UNIQUE NOT NULL,
                username      TEXT,
                role          TEXT,
                registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS dehqonlar (
                id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id        INTEGER UNIQUE NOT NULL,
                full_name          TEXT    NOT NULL,
                phone              TEXT    NOT NULL,
                address            TEXT    NOT NULL,
                latitude           REAL,
                longitude          REAL,
                watermelon_variety TEXT    NOT NULL,
                field_area         REAL    NOT NULL,
                expected_harvest   REAL    NOT NULL,
                ready_date         TEXT    NOT NULL,
                photos             TEXT    DEFAULT '[]',
                status             TEXT    DEFAULT 'ripening',
                created_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS savdogorlar (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                full_name   TEXT    NOT NULL,
                phone       TEXT    NOT NULL,
                region      TEXT    NOT NULL,
                capacity    REAL    NOT NULL,
                truck_type  TEXT    NOT NULL,
                destination TEXT    NOT NULL,
                status      TEXT    DEFAULT 'active',
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()
    logging.info("✅ Ma'lumotlar bazasi tayyor")


def _row_to_dict(row: aiosqlite.Row) -> Dict[str, Any]:
    return dict(row)


# ── Users ──────────────────────────────────────────────────────────────────

async def get_user(telegram_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)
        ) as cur:
            row = await cur.fetchone()
    return _row_to_dict(row) if row else None


async def upsert_user(telegram_id: int, username: str, role: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO users (telegram_id, username, role)
               VALUES (?, ?, ?)
               ON CONFLICT(telegram_id) DO UPDATE SET username=excluded.username, role=excluded.role""",
            (telegram_id, username, role),
        )
        await db.commit()


# ── Dehqonlar ──────────────────────────────────────────────────────────────

async def get_dehqon(telegram_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM dehqonlar WHERE telegram_id = ?", (telegram_id,)
        ) as cur:
            row = await cur.fetchone()
    return _row_to_dict(row) if row else None


async def create_dehqon(data: Dict) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO dehqonlar
               (telegram_id, full_name, phone, address, latitude, longitude,
                watermelon_variety, field_area, expected_harvest, ready_date, photos, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(telegram_id) DO UPDATE SET
                 full_name=excluded.full_name, phone=excluded.phone,
                 address=excluded.address, latitude=excluded.latitude,
                 longitude=excluded.longitude, watermelon_variety=excluded.watermelon_variety,
                 field_area=excluded.field_area, expected_harvest=excluded.expected_harvest,
                 ready_date=excluded.ready_date, photos=excluded.photos,
                 status=excluded.status""",
            (
                data["telegram_id"], data["full_name"], data["phone"],
                data["address"], data.get("latitude"), data.get("longitude"),
                data["watermelon_variety"], data["field_area"],
                data["expected_harvest"], data["ready_date"],
                json.dumps(data.get("photos", [])), data.get("status", "ripening"),
            ),
        )
        await db.commit()


async def update_dehqon_status(telegram_id: int, status: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE dehqonlar SET status = ? WHERE telegram_id = ?", (status, telegram_id)
        )
        await db.commit()


async def update_dehqon_photos(telegram_id: int, photos: List[str]) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE dehqonlar SET photos = ? WHERE telegram_id = ?",
            (json.dumps(photos), telegram_id),
        )
        await db.commit()


async def get_all_dehqonlar(status: Optional[str] = None) -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if status:
            async with db.execute(
                "SELECT * FROM dehqonlar WHERE status = ? ORDER BY created_at DESC", (status,)
            ) as cur:
                rows = await cur.fetchall()
        else:
            async with db.execute(
                "SELECT * FROM dehqonlar ORDER BY created_at DESC"
            ) as cur:
                rows = await cur.fetchall()
    return [_row_to_dict(r) for r in rows]


async def search_dehqonlar(variety: Optional[str] = None) -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        query = "SELECT * FROM dehqonlar WHERE status != 'sold' AND status != 'inactive'"
        params: List[Any] = []
        if variety:
            query += " AND LOWER(watermelon_variety) LIKE ?"
            params.append(f"%{variety.lower()}%")
        query += " ORDER BY created_at DESC"
        async with db.execute(query, params) as cur:
            rows = await cur.fetchall()
    return [_row_to_dict(r) for r in rows]


# ── Savdogorlar ────────────────────────────────────────────────────────────

async def get_savdogor(telegram_id: int) -> Optional[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM savdogorlar WHERE telegram_id = ?", (telegram_id,)
        ) as cur:
            row = await cur.fetchone()
    return _row_to_dict(row) if row else None


async def create_savdogor(data: Dict) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO savdogorlar
               (telegram_id, full_name, phone, region, capacity, truck_type, destination, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(telegram_id) DO UPDATE SET
                 full_name=excluded.full_name, phone=excluded.phone,
                 region=excluded.region, capacity=excluded.capacity,
                 truck_type=excluded.truck_type, destination=excluded.destination""",
            (
                data["telegram_id"], data["full_name"], data["phone"],
                data["region"], data["capacity"], data["truck_type"],
                data["destination"], data.get("status", "active"),
            ),
        )
        await db.commit()


async def get_all_savdogorlar() -> List[Dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM savdogorlar WHERE status = 'active' ORDER BY created_at DESC"
        ) as cur:
            rows = await cur.fetchall()
    return [_row_to_dict(r) for r in rows]


# ── Stats ──────────────────────────────────────────────────────────────────

async def get_stats() -> Dict[str, int]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM dehqonlar") as cur:
            dehqonlar = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM savdogorlar") as cur:
            savdogorlar = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM dehqonlar WHERE status='ready'") as cur:
            ready = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM dehqonlar WHERE status='ripening'") as cur:
            ripening = (await cur.fetchone())[0]
        async with db.execute("SELECT COUNT(*) FROM dehqonlar WHERE status='sold'") as cur:
            sold = (await cur.fetchone())[0]
    return {
        "dehqonlar": dehqonlar,
        "savdogorlar": savdogorlar,
        "ready": ready,
        "ripening": ripening,
        "sold": sold,
    }
