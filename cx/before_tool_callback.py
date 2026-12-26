# Paste into CX Studio's Before tool call callback editor.
# Runtime types are supplied in its template. Confirm the exact operation name in traces.
def before_tool_callback(tool: Tool, input: dict, callback_context: CallbackContext):
    # The console-generated OpenAPI tool name may differ; adjust these names after inspecting a trace.
    if tool.name not in ("create_demo_booking", "create_booking", "autocare_create_booking"):
        return None
    body = input.get("body", input)
    if not isinstance(body, dict) or body.get("confirmed") is not True:
        return {"status":"confirmation_required"}
    return None
