import hashlib
import json
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.config import DB_PATH, DEFAULT_SETTINGS


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str, salt: str | None = None) -> str:
    if salt is None:
        salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return secrets.compare_digest(derived.hex(), expected_hex)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SAMPLE_INDIAN_VEHICLES: List[Dict[str, Any]] = [
    {
        "registration_number": "KA01AB1234",
        "vehicle_model": "City ZX",
        "manufacturer": "Honda",
        "colour": "White",
        "vehicle_type": "Car",
        "fuel_type": "Petrol",
        "registration_status": "ACTIVE",
        "rto_location": "Koramangala RTO, Bengaluru (Fictional Sample)",
        "registration_year": 2022,
    },
    {
        "registration_number": "MH12DE5678",
        "vehicle_model": "Nexon EV Max",
        "manufacturer": "Tata",
        "colour": "Blue",
        "vehicle_type": "SUV",
        "fuel_type": "Electric",
        "registration_status": "ACTIVE",
        "rto_location": "Pune Central RTO (Fictional Sample)",
        "registration_year": 2023,
    },
    {
        "registration_number": "DL04CA9012",
        "vehicle_model": "Creta SX",
        "manufacturer": "Hyundai",
        "colour": "Silver",
        "vehicle_type": "SUV",
        "fuel_type": "Diesel",
        "registration_status": "ACTIVE",
        "rto_location": "Janakpuri Zonal Office, Delhi (Fictional Sample)",
        "registration_year": 2021,
    },
    {
        "registration_number": "TN09XY4321",
        "vehicle_model": "Swift VXi",
        "manufacturer": "Maruti Suzuki",
        "colour": "Red",
        "vehicle_type": "Car",
        "fuel_type": "Petrol",
        "registration_status": "ACTIVE",
        "rto_location": "Chennai West RTO (Fictional Sample)",
        "registration_year": 2020,
    },
    {
        "registration_number": "KA05MN7788",
        "vehicle_model": "XUV700 AX7",
        "manufacturer": "Mahindra",
        "colour": "Black",
        "vehicle_type": "SUV",
        "fuel_type": "Diesel",
        "registration_status": "SUSPENDED",
        "rto_location": "Jayanagar RTO, Bengaluru (Fictional Sample)",
        "registration_year": 2022,
    },
    {
        "registration_number": "TS07EF3456",
        "vehicle_model": "Classic 350",
        "manufacturer": "Royal Enfield",
        "colour": "Green",
        "vehicle_type": "Motorcycle",
        "fuel_type": "Petrol",
        "registration_status": "ACTIVE",
        "rto_location": "Kondapur RTA, Hyderabad (Fictional Sample)",
        "registration_year": 2023,
    },
    {
        "registration_number": "GJ01KL8899",
        "vehicle_model": "Innova Crysta",
        "manufacturer": "Toyota",
        "colour": "Grey",
        "vehicle_type": "SUV",
        "fuel_type": "Diesel",
        "registration_status": "EXPIRED",
        "rto_location": "Ahmedabad RTO (Fictional Sample)",
        "registration_year": 2010,
    },
    {
        "registration_number": "UP16PQ2468",
        "vehicle_model": "Eeco Cargo",
        "manufacturer": "Maruti Suzuki",
        "colour": "White",
        "vehicle_type": "Van",
        "fuel_type": "CNG",
        "registration_status": "BLACKLISTED",
        "rto_location": "Noida ARTO (Fictional Sample)",
        "registration_year": 2019,
    },
    {
        "registration_number": "KL07UV9753",
        "vehicle_model": "Seltos HTX",
        "manufacturer": "Kia",
        "colour": "White",
        "vehicle_type": "SUV",
        "fuel_type": "Petrol",
        "registration_status": "ACTIVE",
        "rto_location": "Ernakulam RTO (Fictional Sample)",
        "registration_year": 2024,
    },
    {
        "registration_number": "WB02RS1357",
        "vehicle_model": "Prima 5530.S",
        "manufacturer": "Tata",
        "colour": "Yellow",
        "vehicle_type": "Truck",
        "fuel_type": "Diesel",
        "registration_status": "ACTIVE",
        "rto_location": "Kolkata Beltala RTO (Fictional Sample)",
        "registration_year": 2021,
    },
    {
        "registration_number": "RJ14CD6543",
        "vehicle_model": "Activa 6G",
        "manufacturer": "Honda",
        "colour": "Blue",
        "vehicle_type": "Motorcycle",
        "fuel_type": "Petrol",
        "registration_status": "ACTIVE",
        "rto_location": "Jaipur RTO (Fictional Sample)",
        "registration_year": 2022,
    },
    {
        "registration_number": "23BH4512AA",
        "vehicle_model": "Harrier XZ+",
        "manufacturer": "Tata",
        "colour": "Black",
        "vehicle_type": "SUV",
        "fuel_type": "Diesel",
        "registration_status": "ACTIVE",
        "rto_location": "Bharat Series Central Registry (Fictional Sample)",
        "registration_year": 2023,
    },
]


def compute_block_hash(
    block_index: int,
    timestamp: str,
    transaction_id: str,
    event_type: str,
    registration_number: str,
    verification_status: str,
    payload_json: str,
    previous_hash: str,
    nonce: int = 0,
) -> str:
    raw = json.dumps(
        {
            "block_index": block_index,
            "timestamp": timestamp,
            "transaction_id": transaction_id,
            "event_type": event_type,
            "registration_number": registration_number,
            "verification_status": verification_status,
            "payload_json": payload_json,
            "previous_hash": previous_hash,
            "nonce": nonce,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def init_database() -> None:
    conn = get_connection()
    try:
        cur = conn.cursor()

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'ADMIN',
                created_at TEXT NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                registration_number TEXT UNIQUE NOT NULL,
                vehicle_model TEXT NOT NULL,
                manufacturer TEXT NOT NULL,
                colour TEXT NOT NULL,
                vehicle_type TEXT NOT NULL,
                fuel_type TEXT NOT NULL,
                registration_status TEXT NOT NULL,
                rto_location TEXT NOT NULL,
                registration_year INTEGER NOT NULL,
                is_fictional_sample INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT UNIQUE NOT NULL,
                detected_plate TEXT NOT NULL,
                corrected_plate TEXT,
                final_plate TEXT NOT NULL,
                ocr_confidence REAL NOT NULL,
                detection_confidence REAL NOT NULL,
                ai_engine TEXT NOT NULL,
                ocr_engine TEXT NOT NULL,
                detection_mode TEXT NOT NULL,
                observed_vehicle_type TEXT,
                observed_colour TEXT,
                observed_manufacturer TEXT,
                checkpoint_name TEXT NOT NULL,
                status TEXT NOT NULL,
                reasons_json TEXT NOT NULL,
                fraud_flags_json TEXT NOT NULL,
                original_image_path TEXT,
                annotated_image_path TEXT,
                cropped_plate_path TEXT,
                block_index INTEGER,
                block_hash TEXT,
                checked_by TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS blockchain_blocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                block_index INTEGER UNIQUE NOT NULL,
                timestamp TEXT NOT NULL,
                transaction_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                registration_number TEXT NOT NULL,
                verification_status TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL,
                nonce INTEGER NOT NULL DEFAULT 0
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        now = utc_now_iso()

        # Seed default admin user if users table is empty
        cur.execute("SELECT COUNT(*) FROM users;")
        if cur.fetchone()[0] == 0:
            default_pw = os.getenv("ADMIN_DEFAULT_PASSWORD", "Admin@2026")
            cur.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role, created_at)
                VALUES (?, ?, ?, ?, ?);
                """,
                ("admin", hash_password(default_pw), "Traffic Control Administrator", "ADMIN", now),
            )

        # Seed default settings
        for key, value in DEFAULT_SETTINGS.items():
            cur.execute(
                """
                INSERT OR IGNORE INTO settings (key, value, updated_at)
                VALUES (?, ?, ?);
                """,
                (key, value, now),
            )

        # Seed sample Indian vehicle registration dataset
        cur.execute("SELECT COUNT(*) FROM vehicles;")
        if cur.fetchone()[0] == 0:
            for vehicle in SAMPLE_INDIAN_VEHICLES:
                cur.execute(
                    """
                    INSERT INTO vehicles (
                        registration_number, vehicle_model, manufacturer, colour,
                        vehicle_type, fuel_type, registration_status, rto_location,
                        registration_year, is_fictional_sample, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?);
                    """,
                    (
                        vehicle["registration_number"],
                        vehicle["vehicle_model"],
                        vehicle["manufacturer"],
                        vehicle["colour"],
                        vehicle["vehicle_type"],
                        vehicle["fuel_type"],
                        vehicle["registration_status"],
                        vehicle["rto_location"],
                        vehicle["registration_year"],
                        now,
                        now,
                    ),
                )

        # Seed genesis block if blockchain_blocks is empty
        cur.execute("SELECT COUNT(*) FROM blockchain_blocks;")
        if cur.fetchone()[0] == 0:
            genesis_payload = json.dumps(
                {
                    "message": "Genesis Block - Smart Traffic ANPR & Fraud Verification Ledger",
                    "disclaimer": "Local fictional vehicle dataset; no live VAHAN/RTO connection.",
                    "version": "1.0.0",
                },
                sort_keys=True,
            )
            previous_hash = "0" * 64
            genesis_hash = compute_block_hash(
                block_index=0,
                timestamp=now,
                transaction_id="TXN-GENESIS-0000",
                event_type="GENESIS",
                registration_number="GENESIS",
                verification_status="SYSTEM_INIT",
                payload_json=genesis_payload,
                previous_hash=previous_hash,
                nonce=0,
            )
            cur.execute(
                """
                INSERT INTO blockchain_blocks (
                    block_index, timestamp, transaction_id, event_type,
                    registration_number, verification_status, payload_json,
                    previous_hash, current_hash, nonce
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    0,
                    now,
                    "TXN-GENESIS-0000",
                    "GENESIS",
                    "GENESIS",
                    "SYSTEM_INIT",
                    genesis_payload,
                    previous_hash,
                    genesis_hash,
                    0,
                ),
            )

        conn.commit()
    finally:
        conn.close()
