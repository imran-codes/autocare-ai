def get_demo_repair_status(repair_reference: str, registration: str) -> dict:
    """Return fictional repair status when the matching demo reference and registration are supplied."""
    data = {"REP-1001": ("AB71XYZ","in_progress","Brake pad replacement"),
            "REP-1002": ("CD22ABC","completed","Full service")}
    repair = data.get(repair_reference.strip().upper())
    if not repair or repair[0] != "".join(registration.split()).upper():
        return {"status":"not_found"}
    return {"status":"success","repair_status":repair[1],"work":repair[2]}
