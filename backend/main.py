import json
import logging
import os
from datetime import date
from typing import Literal, Annotated
from pathlib import Path
from fastapi import FastAPI, Header
from fastapi.responses import FileResponse
from backend.chat import create_router as create_chat_router
from pydantic import BaseModel, Field, StrictBool
from backend.business import (KNOWLEDGE, slots_for, booking_key, session_hash,
                              validate_booking, repair_status)
from backend.store import MemoryStore, FirestoreStore

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("autocare")

Service = Literal["mot", "interim_service", "full_service"]

class Booking(BaseModel):
    service: Service
    appointment_date: date
    appointment_time: str = Field(pattern=r"^[0-9]{2}:[0-9]{2}$")
    registration: str = Field(min_length=1, max_length=30)
    customer_name: str = Field(min_length=1, max_length=80)
    confirmed: StrictBool

class RepairLookup(BaseModel):
    reference: str = Field(min_length=1, max_length=40)
    registration: str = Field(min_length=1, max_length=30)

def log(operation, status):
    # Keep customer names, registrations and session IDs out of app logs.
    print(json.dumps({"severity": "INFO", "operation": operation, "status": status}), flush=True)

def create_app(store=None):
    if store is None:
        mode = os.getenv("BOOKING_STORE", "memory")
        if mode not in ("memory", "firestore"):
            raise RuntimeError("Unknown BOOKING_STORE")
        store = (FirestoreStore(os.getenv("BOOKING_COLLECTION", "demo_bookings"))
                 if mode == "firestore" else MemoryStore())
    app = FastAPI(title="AutoCare demo API", version="1.0.0")

    @app.get("/health", operation_id="health")
    def health():
        return {"status": "ok"}

    @app.get("/knowledge", operation_id="get_business_info")
    def knowledge():
        return KNOWLEDGE

    @app.get("/availability", operation_id="check_availability")
    def availability(service: Service, appointment_date: date):
        try:
            candidates = slots_for(service, appointment_date)
        except ValueError as exc:
            return {"status": str(exc), "available_slots": []}
        slots = [time for time in candidates
                 if not store.occupied(booking_key(appointment_date, time))]
        result = {"status": "success" if slots else "unavailable",
                  "available_slots": slots, "appointment_date": appointment_date.isoformat()}
        log("availability", result["status"])
        return result

    @app.post("/bookings", operation_id="create_booking")
    def create_booking(body: Booking, x_session: Annotated[str, Header(min_length=1, max_length=512)]):
        try:
            registration = validate_booking(body.service, body.appointment_date,
                                            body.appointment_time, body.registration, body.confirmed)
        except ValueError as exc:
            log("booking", str(exc))
            return {"status": str(exc)}
        key = booking_key(body.appointment_date, body.appointment_time)
        request = {"service": body.service, "appointment_date": body.appointment_date.isoformat(),
                   "appointment_time": body.appointment_time, "registration": registration,
                   "customer_name": body.customer_name.strip(), "session_hash": session_hash(x_session)}
        result = store.reserve(key, request)
        log("booking", result["status"])
        return result

    @app.post("/repairs/status", operation_id="get_repair_status")
    def repairs(body: RepairLookup):
        result = repair_status(body.reference, body.registration)
        log("repair_lookup", result["status"])
        return result
    app.include_router(create_chat_router())

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(Path(__file__).parent / "static" / "index.html")
    return app

app = create_app()
