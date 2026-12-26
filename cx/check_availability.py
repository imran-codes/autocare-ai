from datetime import date, datetime
from zoneinfo import ZoneInfo

def check_availability(
    service_type: str,
    appointment_date: str
) -> dict:
    """Find fictional available appointment slots."""

    day = date.fromisoformat(appointment_date)

    today = datetime.now(
        ZoneInfo("Europe/London")
    ).date()

    if day <= today:
        return {
            "status": "future_date_required",
            "available_slots": []
        }

    if day.weekday() == 6:
        return {
            "status": "unavailable",
            "available_slots": []
        }

    slots = (
        ["09:30", "11:00"]
        if day.weekday() == 5
        else ["10:30", "14:00"]
    )

    return {
        "status": "success",
        "available_slots": slots
    }