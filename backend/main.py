"""FastAPI backend for FinPay – Indian Digital Payment Monitoring & Analytics."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend import payment_service  # noqa: E402

SIM_HTML = ROOT_DIR / "frontend" / "payment-simulator" / "index.html"

app = FastAPI(title="FinPay — Indian Digital Payment Monitoring API", version="1.0.0")


class CreatePaymentRequest(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=100)
    customer_email: str = Field(..., min_length=3, max_length=120)
    merchant_id: int = Field(1, ge=1, le=5)
    gateway_id: int = Field(1, ge=1, le=4)
    method_id: int = Field(1, ge=1, le=5)
    region_id: int = Field(1, ge=1, le=8)
    amount_inr: float = Field(..., gt=0, le=10_000_000)
    payment_ref: str | None = Field(None, max_length=40)
    auto_confirm: bool = True
    final_status: str = Field("SUCCESS", pattern="^(PENDING|SUCCESS|FAILED|SETTLED)$")
    risk_score: int | None = Field(None, ge=0, le=100)
    failure_reason: str | None = Field(None, max_length=60)
    is_blocked: bool = False


class StatusUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(PENDING|SUCCESS|FAILED|SETTLED)$")
    failure_reason: str | None = Field(None, max_length=60)
    is_blocked: bool | None = None
    risk_score: int | None = Field(None, ge=0, le=100)


@app.get("/")
def simulator_ui() -> FileResponse:
    return FileResponse(str(SIM_HTML))


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    try:
        return payment_service.check_health()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database health check failed: {exc}") from exc


@app.post("/api/payments")
def api_create_payment(req: CreatePaymentRequest) -> dict[str, Any]:
    try:
        return payment_service.create_payment(
            customer_name=req.customer_name,
            customer_email=req.customer_email,
            merchant_id=req.merchant_id,
            gateway_id=req.gateway_id,
            method_id=req.method_id,
            region_id=req.region_id,
            amount_inr=req.amount_inr,
            payment_ref=req.payment_ref,
            auto_confirm=req.auto_confirm,
            final_status=req.final_status,
            risk_score=req.risk_score,
            failure_reason=req.failure_reason,
            is_blocked=req.is_blocked,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Internal server error: {exc}") from exc


@app.get("/api/payments")
def api_list_payments(
    limit: int = Query(25, ge=1),
    status: str | None = Query(None),
    days: int | None = Query(None, ge=0),
    blocked_only: bool = Query(False),
) -> dict[str, Any]:
    try:
        return payment_service.list_payments(
            limit=limit,
            status=status,
            days=days,
            blocked_only=blocked_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Internal server error: {exc}") from exc


@app.get("/api/payments/{payment_ref}")
def api_get_payment(payment_ref: str) -> dict[str, Any]:
    try:
        row = payment_service.get_payment_by_ref(payment_ref)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Internal server error: {exc}") from exc
    if not row:
        raise HTTPException(status_code=404, detail=f"Payment '{payment_ref}' not found.")
    return row


@app.patch("/api/payments/{payment_ref}/status")
def api_update_status(payment_ref: str, req: StatusUpdateRequest) -> dict[str, Any]:
    try:
        return payment_service.update_payment_status(
            payment_ref,
            req.status,
            failure_reason=req.failure_reason,
            is_blocked=req.is_blocked,
            risk_score=req.risk_score,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Internal server error: {exc}") from exc


@app.get("/api/ops")
def api_list_ops(limit: int = Query(25, ge=1)) -> dict[str, Any]:
    try:
        return payment_service.list_ops_logs(limit=limit)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Internal server error: {exc}") from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=os.getenv("API_HOST", "0.0.0.0"), port=int(os.getenv("API_PORT", "8600")))
