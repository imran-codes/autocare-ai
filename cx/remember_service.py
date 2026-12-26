def remember_service(service: str) -> dict:
    """Store an allowed service preference in the current conversation."""
    if service not in ("mot","interim_service","full_service"):
        return {"status":"unsupported_service"}
    context.variables["selected_service"] = service
    return {"status":"success","selected_service":service}
