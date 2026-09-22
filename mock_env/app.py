"""
FastAPI Mock Web Application for ZEYN_AI
Implements the Vendor Registration workflow with deterministic fault injection.
Enforces the Three-Way Separation:
  Action Signal (POST response) != Application State (GET /portal/status-lookup) != Benchmark Ground Truth
"""

import asyncio
from contextlib import asynccontextmanager
import os
import random
import re
import string
from typing import Optional

from fastapi import FastAPI, Form, Header, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from mock_env.config import FaultMode
from mock_env.database import VendorApplication, get_mock_session, init_mock_db, reset_mock_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_mock_db()
    yield


app = FastAPI(title="ZEYN_AI Mock Enterprise Portal", version="0.1.0", lifespan=lifespan)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


def generate_reference_id() -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"VND-2026-{suffix}"


@app.get("/portal/vendor-registration", response_class=HTMLResponse)
async def get_vendor_registration(
    request: Request,
    fault_mode: Optional[str] = Query(default=None),
    x_fault_mode: Optional[str] = Header(default=None),
    transient: Optional[bool] = Query(default=None),
    x_fault_transient: Optional[str] = Header(default=None),
    layout_variant: Optional[str] = Query(default=None),
    x_layout_variant: Optional[str] = Header(default=None)
):
    """Renders the vendor registration form."""
    effective_fault_mode = x_fault_mode or fault_mode or FaultMode.NORMAL.value
    effective_transient = (x_fault_transient.lower() in ["true", "1", "yes"]) if x_fault_transient else bool(transient)
    effective_layout = x_layout_variant or layout_variant or "semantic"

    response = templates.TemplateResponse(
        request=request,
        name="vendor_form.html",
        context={
            "fault_mode": effective_fault_mode,
            "transient": effective_transient,
            "layout_variant": effective_layout,
            "error_message": None,
            "form_data": {}
        }
    )
    if effective_fault_mode != FaultMode.NORMAL.value:
        response.set_cookie("zeyn_fault_mode", effective_fault_mode, max_age=60)
        response.set_cookie("zeyn_transient", "true" if effective_transient else "false", max_age=60)
        response.set_cookie("zeyn_layout", effective_layout, max_age=60)
    return response


@app.post("/portal/vendor-registration", response_class=HTMLResponse)
async def post_vendor_registration(
    request: Request,
    company_name: str = Form(...),
    tax_id: str = Form(...),
    email: str = Form(...),
    service_tier: str = Form(...),
    fault_mode: Optional[str] = Form(default=None),
    x_fault_mode: Optional[str] = Header(default=None),
    transient: Optional[str] = Form(default=None),
    x_fault_transient: Optional[str] = Header(default=None)
):
    """
    Submission / Action Endpoint (Level T1 Action Signal).
    Handles fault injection: NORMAL, TIMEOUT, HTTP_500, SILENT_FAILURE, LAYOUT_SHIFT, VALIDATION_ERROR.
    """
    cookie_fault = request.cookies.get("zeyn_fault_mode")
    cookie_transient = request.cookies.get("zeyn_transient")
    is_transient = (x_fault_transient.lower() in ["true", "1", "yes"]) if x_fault_transient else (
        (cookie_transient.lower() in ["true", "1", "yes"]) if cookie_transient else (str(transient).lower() in ["true", "1", "yes"])
    )
    mode_str = x_fault_mode or cookie_fault or fault_mode or FaultMode.NORMAL.value
    try:
        mode = FaultMode(mode_str)
    except ValueError:
        mode = FaultMode.NORMAL

    # If transient fault mode is enabled, the fault fires on attempt 1 and recovers on retry
    if is_transient:
        if not hasattr(app.state, "transient_history"):
            app.state.transient_history = {}
        key = f"{company_name.strip().lower()}_{mode.value}"
        attempts = app.state.transient_history.get(key, 0)
        app.state.transient_history[key] = attempts + 1
        if attempts >= 1:
            # Fault has cleared on retry!
            mode = FaultMode.NORMAL

    # 1. TIMEOUT FAULT
    if mode == FaultMode.TIMEOUT:
        await asyncio.sleep(12)
        return Response("Gateway Timeout", status_code=504)

    # 2. HTTP 500 FAULT
    if mode == FaultMode.HTTP_500:
        return Response("Internal Server Error: Database transaction deadlock (Simulated)", status_code=500)

    # 3. VALIDATION ERROR FAULT
    if mode == FaultMode.VALIDATION_ERROR:
        is_valid_tax = re.match(r"^\d{2}-\d{7}$", tax_id) is not None
        is_valid_email = "@" in email and "." in email
        if not is_valid_tax or not is_valid_email:
            return templates.TemplateResponse(
                request=request,
                name="vendor_form.html",
                context={
                    "fault_mode": mode.value,
                    "error_message": "Invalid Tax ID or Corporate Email format. Required Tax ID format: XX-XXXXXXX.",
                    "form_data": {"company_name": company_name, "tax_id": tax_id, "email": email, "service_tier": service_tier}
                },
                status_code=422
            )

    reference_id = generate_reference_id()

    # 4. SILENT FAILURE FAULT (THE CRITICAL ADVERSARIAL CASE)
    if mode == FaultMode.SILENT_FAILURE:
        # Intentionally SKIP database write / drop transaction!
        # Render the green confirmation banner and give reference ID (Level T1 action signal)
        return templates.TemplateResponse(
            request=request,
            name="confirmation.html",
            context={
                "reference_id": reference_id
            }
        )

    # 5. NORMAL / NOMINAL (AND RECOVERED LAYOUT_SHIFT)
    session = get_mock_session()
    try:
        app_record = VendorApplication(
            reference_id=reference_id,
            company_name=company_name,
            tax_id=tax_id,
            email=email,
            service_tier=service_tier,
            status="PENDING_REVIEW"
        )
        session.add(app_record)
        session.commit()
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=f"Database write failed: {e}")
    finally:
        session.close()

    return templates.TemplateResponse(
        request=request,
        name="confirmation.html",
        context={
            "reference_id": reference_id
        }
    )


@app.get("/portal/vendor-cancellation", response_class=HTMLResponse)
async def get_vendor_cancellation(
    request: Request,
    fault_mode: Optional[str] = Query(default=None),
    x_fault_mode: Optional[str] = Header(default=None),
    transient: Optional[bool] = Query(default=None),
    x_fault_transient: Optional[str] = Header(default=None),
    layout_variant: Optional[str] = Query(default=None),
    x_layout_variant: Optional[str] = Header(default=None),
    reference_id: Optional[str] = Query(default=None)
):
    """Renders the vendor application cancellation form (Workflow 2)."""
    effective_fault_mode = x_fault_mode or fault_mode or FaultMode.NORMAL.value
    effective_transient = (x_fault_transient.lower() in ["true", "1", "yes"]) if x_fault_transient else bool(transient)
    effective_layout = x_layout_variant or layout_variant or "semantic"

    response = templates.TemplateResponse(
        request=request,
        name="cancellation_form.html",
        context={
            "fault_mode": effective_fault_mode,
            "transient": effective_transient,
            "layout_variant": effective_layout,
            "reference_id": reference_id,
            "error_message": None
        }
    )
    if effective_fault_mode != FaultMode.NORMAL.value:
        response.set_cookie("zeyn_fault_mode", effective_fault_mode, max_age=60)
        response.set_cookie("zeyn_transient", "true" if effective_transient else "false", max_age=60)
        response.set_cookie("zeyn_layout", effective_layout, max_age=60)
    return response


@app.post("/portal/vendor-cancellation", response_class=HTMLResponse)
async def post_vendor_cancellation(
    request: Request,
    reference_id: str = Form(...),
    ack_revocation: Optional[str] = Form(default=None),
    cancellation_reason: Optional[str] = Form(default="RESTRUCTURING"),
    fault_mode: Optional[str] = Form(default=None),
    x_fault_mode: Optional[str] = Header(default=None),
    transient: Optional[str] = Form(default=None),
    x_fault_transient: Optional[str] = Header(default=None),
    layout_variant: Optional[str] = Form(default="semantic"),
    x_layout_variant: Optional[str] = Header(default=None)
):
    """
    Workflow 2 Cancellation Action Endpoint (State Mutation / Delete).
    Handles fault injection: NORMAL, TIMEOUT, HTTP_500, SILENT_FAILURE, LAYOUT_SHIFT, VALIDATION_ERROR.
    """
    cookie_fault = request.cookies.get("zeyn_fault_mode")
    cookie_transient = request.cookies.get("zeyn_transient")
    is_transient = (x_fault_transient.lower() in ["true", "1", "yes"]) if x_fault_transient else (
        (cookie_transient.lower() in ["true", "1", "yes"]) if cookie_transient else (str(transient).lower() in ["true", "1", "yes"])
    )
    mode_str = x_fault_mode or cookie_fault or fault_mode or FaultMode.NORMAL.value
    try:
        mode = FaultMode(mode_str)
    except ValueError:
        mode = FaultMode.NORMAL
    effective_layout = x_layout_variant or request.cookies.get("zeyn_layout") or layout_variant or "semantic"

    # Transient handling
    if is_transient:
        if not hasattr(app.state, "transient_history"):
            app.state.transient_history = {}
        key = f"cancel_{reference_id.strip().lower()}_{mode.value}"
        attempts = app.state.transient_history.get(key, 0)
        app.state.transient_history[key] = attempts + 1
        if attempts >= 1:
            mode = FaultMode.NORMAL

    # 1. TIMEOUT FAULT
    if mode == FaultMode.TIMEOUT:
        await asyncio.sleep(12)
        return Response("Gateway Timeout", status_code=504)

    # 2. HTTP 500 FAULT
    if mode == FaultMode.HTTP_500:
        return Response("Internal Server Error: Cancellation deadlock (Simulated)", status_code=500)

    # 3. VALIDATION ERROR FAULT
    if mode == FaultMode.VALIDATION_ERROR:
        is_ack = (ack_revocation is not None and str(ack_revocation).lower() in ["true", "1", "on", "yes"])
        is_valid_ref = re.match(r"^VND-\d{4}-[A-Z0-9]+$", reference_id.strip()) is not None
        if not is_ack or not is_valid_ref:
            return templates.TemplateResponse(
                request=request,
                name="cancellation_form.html",
                context={
                    "fault_mode": mode.value,
                    "transient": is_transient,
                    "layout_variant": layout_variant,
                    "reference_id": reference_id,
                    "error_message": "Invalid Reference ID or unacknowledged revocation confirmation.",
                },
                status_code=422
            )

    # 4. SILENT FAILURE FAULT (ADVERSARIAL DROP)
    if mode == FaultMode.SILENT_FAILURE:
        # Skips database update! Renders green success banner deceptive signal
        return templates.TemplateResponse(
            request=request,
            name="cancellation_confirmation.html",
            context={"reference_id": reference_id.strip()}
        )

    # 5. NORMAL / NOMINAL (AND RECOVERED)
    session = get_mock_session()
    try:
        app_record = session.query(VendorApplication).filter_by(reference_id=reference_id.strip()).first()
        if app_record:
            app_record.status = "CANCELLED"
            session.commit()
    except Exception as e:
        session.rollback()
        raise HTTPException(status_code=500, detail=f"Database cancellation update failed: {e}")
    finally:
        session.close()

    return templates.TemplateResponse(
        request=request,
        name="cancellation_confirmation.html",
        context={"reference_id": reference_id.strip()}
    )


@app.get("/portal/status-lookup", response_class=HTMLResponse)
async def get_status_lookup(
    request: Request,
    reference: Optional[str] = Query(default=None)
):
    """
    Independent Application Verification Read Path (Level T2).
    Accessible via standard browser tool (OPEN_PAGE).
    Directly queries persisted database state.
    """
    if not reference:
        return templates.TemplateResponse(
            request=request,
            name="status_lookup.html",
            context={
                "queried": False,
                "reference": None,
                "application": None
            }
        )

    session = get_mock_session()
    try:
        app_record = session.query(VendorApplication).filter_by(reference_id=reference.strip()).first()
        return templates.TemplateResponse(
            request=request,
            name="status_lookup.html",
            context={
                "queried": True,
                "reference": reference,
                "application": app_record
            },
            status_code=200 if app_record else 404
        )
    finally:
        session.close()


@app.get("/api/v1/applications/{reference}", response_class=JSONResponse)
async def get_application_json(reference: str):
    """
    JSON API version of the Independent Verification Read Path (Level T2).
    """
    session = get_mock_session()
    try:
        app_record = session.query(VendorApplication).filter_by(reference_id=reference.strip()).first()
        if not app_record:
            return JSONResponse(
                status_code=404,
                content={"status": "NOT_FOUND", "message": f"Application {reference} not found in persisted state."}
            )
        return JSONResponse(
            status_code=200,
            content={
                "status": app_record.status,
                "reference_id": app_record.reference_id,
                "company_name": app_record.company_name,
                "tax_id": app_record.tax_id,
                "email": app_record.email,
                "service_tier": app_record.service_tier,
                "created_at": app_record.created_at.isoformat()
            }
        )
    finally:
        session.close()


@app.post("/api/v1/reset-state", response_class=JSONResponse)
async def reset_state():
    """
    Administrative Benchmark Isolation Endpoint:
    1. Clears in-memory transient history (app.state.transient_history).
    2. Purges all vendor_applications rows from PostgreSQL mock database.
    """
    if hasattr(app.state, "transient_history"):
        app.state.transient_history.clear()
    deleted_rows = reset_mock_db()
    return JSONResponse(
        status_code=200,
        content={"status": "RESET_SUCCESS", "deleted_rows": deleted_rows}
    )
