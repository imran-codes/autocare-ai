"""Deterministic rules for a fictional UK garage."""
from datetime import date, datetime
from zoneinfo import ZoneInfo
import re
from hashlib import sha256

SERVICES = {"mot": 4999, "interim_service": 12900, "full_service": 24900}
REPAIRS = {
    "REP-1001": ("AB71XYZ", "in_progress", "Brake pad replacement"),
    "REP-1002": ("CD22ABC", "completed", "Full service"),
}
KNOWLEDGE = {
    "business": "AutoCare Motors (fictional)",
    "opening_hours": "Mon–Fri 8am–6pm; Sat 9am–1pm; Sun closed",
    "prices": {"mot": "£49.99", "interim_service": "From £129", "full_service": "From £249"},
    "policies": ["Arrive 10 minutes early", "MOT takes approximately 60 minutes",
                 "Cancel 24 hours in advance", "Final repair prices require technician assessment"],
}

def normalise_registration(value: str) -> str:
    return "".join(value.split()).upper()

def slots_for(service: str, requested_date: date, today: date | None = None) -> list[str]:
    if service not in SERVICES:
        raise ValueError("unsupported_service")
    today = today or datetime.now(ZoneInfo("Europe/London")).date()
    # Demo does not support bookings on the current day.
    if requested_date <= today:
        raise ValueError("future_date_required")
    if requested_date.weekday() == 6:
        return []
    return ["09:30", "11:00"] if requested_date.weekday() == 5 else ["10:30", "14:00"]

def booking_key(appointment_date: date, appointment_time: str) -> str:
    # A single workshop bay: different services compete for the same slot.
    return f"{appointment_date.isoformat()}_{appointment_time.replace(':', '')}"

def session_hash(session: str) -> str:
    return sha256(session.encode()).hexdigest()

def validate_booking(service: str, appointment_date: date, appointment_time: str,
                     registration: str, confirmed: bool) -> str:
    if not confirmed:
        raise ValueError("confirmation_required")
    registration = normalise_registration(registration)
    # Demo scope: modern UK format only; do not use as a production validator.
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z]{3}", registration):
        raise ValueError("invalid_registration")
    if appointment_time not in slots_for(service, appointment_date):
        raise ValueError("invalid_slot")
    return registration

def repair_status(reference: str, registration: str) -> dict:
    repair = REPAIRS.get(reference.strip().upper())
    if not repair or repair[0] != normalise_registration(registration):
        return {"status": "not_found"}
    return {"status": "success", "repair_status": repair[1], "work": repair[2]}
