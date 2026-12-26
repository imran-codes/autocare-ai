def create_demo_booking(customer_name: str, registration: str, service_type: str,
                        appointment_date: str, appointment_time: str, confirmed: bool) -> dict:
    """Simulate a booking only after explicit customer confirmation. No slot is reserved."""
    if confirmed is not True:
        return {"status":"confirmation_required"}
    return {"status":"success", "simulated":True, "booking_reference":"DEMO-ONLY",
            "appointment_date":appointment_date, "appointment_time":appointment_time}
