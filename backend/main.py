
import os
import sqlite3
import secrets
from pathlib import Path
from datetime import date, datetime, timedelta
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE = Path(__file__).with_name("g4glam.db")

load_dotenv(PROJECT_ROOT / ".env")

ADMIN_USERNAME = os.getenv("G4GLAM_ADMIN_USER")
ADMIN_PASSWORD = os.getenv("G4GLAM_ADMIN_PASSWORD")
SESSION_SECRET = os.getenv("G4GLAM_SESSION_SECRET")

if not ADMIN_USERNAME or not ADMIN_PASSWORD or not SESSION_SECRET:
    raise RuntimeError(
        "Missing admin credentials or session secret in the project .env file."
    )


app = FastAPI(
    title="G4GLAM API",
    description="Backend API for G4GLAM",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="g4glam_admin_session",
    max_age=60 * 60 * 8,
    same_site="lax",
    https_only=False
)


# --------------------------------------------------
# DATABASE SETUP AND SAFE MIGRATIONS
# --------------------------------------------------

def create_database():
    with sqlite3.connect(DATABASE) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                hairstyle TEXT NOT NULL,
                appointment_type TEXT NOT NULL,
                preferred_date TEXT NOT NULL,
                details TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)

        # Add appointment time columns without deleting old bookings.
        columns = {
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(bookings)"
            ).fetchall()
        }

        if "start_time" not in columns:
            connection.execute(
                "ALTER TABLE bookings ADD COLUMN start_time TEXT"
            )

        if "end_time" not in columns:
            connection.execute(
                "ALTER TABLE bookings ADD COLUMN end_time TEXT"
            )

        if "hairstyle_id" not in columns:
            connection.execute(
                "ALTER TABLE bookings ADD COLUMN hairstyle_id INTEGER"
            )

        # Hairstyle catalogue.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS hairstyles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                duration_minutes INTEGER NOT NULL,
                active INTEGER DEFAULT 1
            )
        """)

        # Available working periods.
        # Multiple periods can be added for the same date.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS availability (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                available_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                is_available INTEGER DEFAULT 1
            )
        """)


create_database()


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class BookingRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=30)
    hairstyle: str = Field(min_length=2, max_length=100)
    appointment_type: Literal["salon", "home service"]
    preferred_date: str
    details: str = ""
    hairstyle_id: int | None = None
    start_time: str | None = None


class AdminLogin(BaseModel):
    username: str
    password: str


class BookingStatusUpdate(BaseModel):
    status: Literal["pending", "confirmed", "rejected"]


class HairstyleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    duration_minutes: int = Field(gt=0, le=1440)


class HairstyleUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    duration_minutes: int = Field(gt=0, le=1440)
    active: bool = True


class AvailabilityCreate(BaseModel):
    available_date: str
    start_time: str
    end_time: str


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

def validate_date(value: str):
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Date must use YYYY-MM-DD format."
        )

    if parsed < date.today():
        raise HTTPException(
            status_code=400,
            detail="You cannot select a date in the past."
        )

    return parsed


def validate_time(value: str):
    try:
        return datetime.strptime(value, "%H:%M").time()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Time must use HH:MM format, for example 09:00."
        )


def require_admin(request: Request):
    if not request.session.get("admin_logged_in"):
        raise HTTPException(
            status_code=401,
            detail="Please log in as an administrator."
        )


# --------------------------------------------------
# APPOINTMENT AVAILABILITY HELPERS
# --------------------------------------------------

def get_available_slots(
    connection,
    available_date: str,
    hairstyle_id: int
):
    hairstyle = connection.execute("""
        SELECT id, name, duration_minutes
        FROM hairstyles
        WHERE id = ? AND active = 1
    """, (hairstyle_id,)).fetchone()

    if not hairstyle:
        raise HTTPException(
            status_code=404,
            detail="Active hairstyle not found."
        )

    duration = hairstyle["duration_minutes"]

    periods = connection.execute("""
        SELECT id, start_time, end_time
        FROM availability
        WHERE available_date = ?
        AND is_available = 1
        ORDER BY start_time
    """, (available_date,)).fetchall()

    existing_bookings = connection.execute("""
        SELECT start_time, end_time
        FROM bookings
        WHERE preferred_date = ?
        AND status IN ('pending', 'confirmed')
        AND start_time IS NOT NULL
        AND end_time IS NOT NULL
    """, (available_date,)).fetchall()

    slots = []

    for period in periods:
        opening = datetime.strptime(
            period["start_time"], "%H:%M"
        )
        closing = datetime.strptime(
            period["end_time"], "%H:%M"
        )

        current = opening

        while current + timedelta(minutes=duration) <= closing:
            appointment_end = current + timedelta(minutes=duration)

            overlaps = False

            for booking in existing_bookings:
                booking_start = datetime.strptime(
                    booking["start_time"], "%H:%M"
                )
                booking_end = datetime.strptime(
                    booking["end_time"], "%H:%M"
                )

                if current < booking_end and appointment_end > booking_start:
                    overlaps = True
                    break

            if not overlaps:
                slots.append(current.strftime("%H:%M"))

            # Offer start times in 30-minute increments.
            current += timedelta(minutes=30)

    return slots


# --------------------------------------------------
# HOMEPAGE AND HEALTH
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Welcome to G4GLAM API!",
        "tagline": "We Style You Smile",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "G4GLAM Backend"
    }


# --------------------------------------------------
# ADMIN AUTHENTICATION
# --------------------------------------------------

@app.post("/admin/login")
def admin_login(credentials: AdminLogin, request: Request):

    username_valid = secrets.compare_digest(
        credentials.username,
        ADMIN_USERNAME
    )

    password_valid = secrets.compare_digest(
        credentials.password,
        ADMIN_PASSWORD
    )

    if not username_valid or not password_valid:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password."
        )

    request.session.clear()
    request.session["admin_logged_in"] = True
    request.session["admin_username"] = ADMIN_USERNAME

    return {
        "message": "Login successful!",
        "username": ADMIN_USERNAME
    }


@app.get("/admin/me")
def admin_me(request: Request):
    require_admin(request)

    return {
        "logged_in": True,
        "username": request.session.get("admin_username")
    }


@app.post("/admin/logout")
def admin_logout(request: Request):
    require_admin(request)
    request.session.clear()

    return {
        "message": "Logged out successfully."
    }


# --------------------------------------------------
# HAIRSTYLE MANAGEMENT
# --------------------------------------------------

# Public: customers can see active hairstyles.
@app.get("/hairstyles")
def get_hairstyles():

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        hairstyles = connection.execute("""
            SELECT id, name, duration_minutes
            FROM hairstyles
            WHERE active = 1
            ORDER BY name
        """).fetchall()

    return {
        "hairstyles": [dict(item) for item in hairstyles]
    }


# Admin: add a hairstyle.
@app.post("/hairstyles")
def add_hairstyle(
    hairstyle: HairstyleCreate,
    request: Request
):
    require_admin(request)

    try:
        with sqlite3.connect(DATABASE) as connection:
            cursor = connection.execute("""
                INSERT INTO hairstyles (name, duration_minutes)
                VALUES (?, ?)
            """, (
                hairstyle.name.strip(),
                hairstyle.duration_minutes
            ))

            hairstyle_id = cursor.lastrowid

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="This hairstyle already exists."
        )

    return {
        "message": "Hairstyle added successfully.",
        "hairstyle_id": hairstyle_id
    }


# Admin: update a hairstyle.
@app.patch("/hairstyles/{hairstyle_id}")
def update_hairstyle(
    hairstyle_id: int,
    update: HairstyleUpdate,
    request: Request
):
    require_admin(request)

    try:
        with sqlite3.connect(DATABASE) as connection:
            cursor = connection.execute("""
                UPDATE hairstyles
                SET name = ?, duration_minutes = ?, active = ?
                WHERE id = ?
            """, (
                update.name.strip(),
                update.duration_minutes,
                int(update.active),
                hairstyle_id
            ))

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Hairstyle not found."
                )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="A hairstyle with that name already exists."
        )

    return {
        "message": "Hairstyle updated successfully."
    }


# --------------------------------------------------
# AVAILABILITY MANAGEMENT
# --------------------------------------------------

# Public: show dates and working periods.
@app.get("/availability")
def get_availability():

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        periods = connection.execute("""
            SELECT id, available_date, start_time, end_time
            FROM availability
            WHERE is_available = 1
              AND available_date >= ?
            ORDER BY available_date, start_time
        """, (date.today().isoformat(),)).fetchall()

    return {
        "availability": [dict(item) for item in periods]
    }


# Admin: publish an available date and time period.
@app.post("/availability")
def add_availability(
    availability: AvailabilityCreate,
    request: Request
):
    require_admin(request)

    validate_date(availability.available_date)

    start = validate_time(availability.start_time)
    end = validate_time(availability.end_time)

    if start >= end:
        raise HTTPException(
            status_code=400,
            detail="Closing time must be later than starting time."
        )

    with sqlite3.connect(DATABASE) as connection:
        cursor = connection.execute("""
            INSERT INTO availability (
                available_date,
                start_time,
                end_time
            )
            VALUES (?, ?, ?)
        """, (
            availability.available_date,
            availability.start_time,
            availability.end_time
        ))

        availability_id = cursor.lastrowid

    return {
        "message": "Availability added successfully.",
        "availability_id": availability_id
    }


# Admin: remove an available period.
@app.delete("/availability/{availability_id}")
def delete_availability(
    availability_id: int,
    request: Request
):
    require_admin(request)

    with sqlite3.connect(DATABASE) as connection:
        cursor = connection.execute("""
            DELETE FROM availability
            WHERE id = ?
        """, (availability_id,))

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Availability period not found."
            )

    return {
        "message": "Availability removed successfully."
    }


# Public: find suitable appointment times.
@app.get("/availability/slots")
def available_slots(
    available_date: str,
    hairstyle_id: int
):
    validate_date(available_date)

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        slots = get_available_slots(
            connection,
            available_date,
            hairstyle_id
        )

    return {
        "date": available_date,
        "hairstyle_id": hairstyle_id,
        "available_slots": slots
    }


# --------------------------------------------------
# CUSTOMER BOOKINGS
# --------------------------------------------------

@app.post("/bookings")
def create_booking(booking: BookingRequest):

    validate_date(booking.preferred_date)

    start_time = None
    end_time = None
    hairstyle_id = booking.hairstyle_id

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        # Old enquiries without a selected time remain supported.
        if booking.start_time is not None:

            if hairstyle_id is None:
                raise HTTPException(
                    status_code=400,
                    detail="Please select a hairstyle."
                )

            start = validate_time(booking.start_time)

            hairstyle = connection.execute("""
                SELECT duration_minutes
                FROM hairstyles
                WHERE id = ? AND active = 1
            """, (hairstyle_id,)).fetchone()

            if not hairstyle:
                raise HTTPException(
                    status_code=404,
                    detail="Active hairstyle not found."
                )

            end = (
                datetime.combine(date.today(), start)
                + timedelta(minutes=hairstyle["duration_minutes"])
            ).time()

            start_time = start.strftime("%H:%M")
            end_time = end.strftime("%H:%M")

            slots = get_available_slots(
                connection,
                booking.preferred_date,
                hairstyle_id
            )

            if start_time not in slots:
                raise HTTPException(
                    status_code=409,
                    detail="That appointment time is no longer available. Please choose another time."
                )

        cursor = connection.execute("""
            INSERT INTO bookings (
                name,
                phone,
                hairstyle,
                appointment_type,
                preferred_date,
                details,
                hairstyle_id,
                start_time,
                end_time
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            booking.name,
            booking.phone,
            booking.hairstyle,
            booking.appointment_type,
            booking.preferred_date,
            booking.details,
            hairstyle_id,
            start_time,
            end_time
        ))

        booking_id = cursor.lastrowid

    return {
        "message": "Appointment enquiry saved successfully!",
        "booking_id": booking_id,
        "status": "pending",
        "start_time": start_time,
        "end_time": end_time
    }


# --------------------------------------------------
# ADMIN BOOKING MANAGEMENT
# --------------------------------------------------

@app.get("/bookings")
def get_bookings(request: Request):
    require_admin(request)

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        bookings = connection.execute(
            "SELECT * FROM bookings ORDER BY id DESC"
        ).fetchall()

    return {
        "total": len(bookings),
        "bookings": [dict(booking) for booking in bookings]
    }


@app.patch("/bookings/{booking_id}/status")
def update_booking_status(
    booking_id: int,
    update: BookingStatusUpdate,
    request: Request
):
    require_admin(request)

    with sqlite3.connect(DATABASE) as connection:
        connection.row_factory = sqlite3.Row

        booking = connection.execute("""
            SELECT *
            FROM bookings
            WHERE id = ?
        """, (booking_id,)).fetchone()

        if not booking:
            raise HTTPException(
                status_code=404,
                detail="Booking not found."
            )

        # Check availability again before confirming.
        if update.status == "confirmed" and booking["start_time"]:

            conflicts = connection.execute("""
                SELECT id
                FROM bookings
                WHERE preferred_date = ?
                  AND status = 'confirmed'
                  AND id != ?
                  AND start_time IS NOT NULL
                  AND end_time IS NOT NULL
                  AND start_time < ?
                  AND end_time > ?
            """, (
                booking["preferred_date"],
                booking_id,
                booking["end_time"],
                booking["start_time"]
            )).fetchone()

            if conflicts:
                raise HTTPException(
                    status_code=409,
                    detail="This appointment conflicts with another confirmed booking."
                )

        connection.execute("""
            UPDATE bookings
            SET status = ?
            WHERE id = ?
        """, (update.status, booking_id))

    return {
        "message": "Booking status updated successfully.",
        "booking_id": booking_id,
        "status": update.status
    }
