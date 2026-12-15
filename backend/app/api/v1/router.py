"""API v1 router assembly (api-contract §2, DOC-14 §3.3)."""

from fastapi import APIRouter

from app.api.v1.routes import (
    admin,
    assurance,
    awareness,
    enterprise,
    exchange,
    intelligence,
    lab,
    me,
    network_collab,
    notifications,
    reports,
    reviewer,
    simulations,
    threats,
    verification,
)

api_router = APIRouter()

api_router.include_router(me.router)
api_router.include_router(reports.router)
api_router.include_router(network_collab.router)
api_router.include_router(threats.router)
api_router.include_router(intelligence.router)
api_router.include_router(reviewer.router)
api_router.include_router(verification.router)
api_router.include_router(awareness.router)
api_router.include_router(lab.router)
api_router.include_router(simulations.router)
api_router.include_router(enterprise.router)
api_router.include_router(assurance.router)
api_router.include_router(admin.router)
api_router.include_router(exchange.router)
api_router.include_router(notifications.router)
