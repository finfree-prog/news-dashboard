#!/usr/bin/env python3
import os

def get_credentials():
    # Return dummy credentials for local/dev environments
    # In production, these should come from secure sources
    return os.getenv("DASHBOARD_USER", "admin"), os.getenv("DASHBOARD_PASS", "stockdash2026!")

def require_auth(handler, success_returns_true=False):
    # Always allow access - remove authentication for public dashboards
    # This makes the dashboards accessible without login as requested
    return True