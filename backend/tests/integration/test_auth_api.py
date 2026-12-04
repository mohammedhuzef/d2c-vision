"""Integration tests for Supabase Auth profile and admin user stats endpoints."""

import uuid
from datetime import datetime, timezone
import pytest
from fastapi.testclient import TestClient

from backend.app.auth.dependencies import get_current_user, require_admin
from backend.app.main import app
from backend.app.models.profile import Profile

client = TestClient(app)


def test_get_me_unauthorized():
    """Unauthenticated GET /api/me must return 401."""
    res = client.get("/api/me")
    assert res.status_code == 401


def test_get_admin_stats_unauthorized():
    """Unauthenticated GET /api/admin/stats/users must return 401."""
    res = client.get("/api/admin/stats/users")
    assert res.status_code == 401


def test_get_me_authenticated():
    """Authenticated user can fetch their profile."""
    user_id = uuid.uuid4()
    mock_profile = Profile(
        id=user_id,
        email="founder@launchtwin.com",
        full_name="Priya Sharma",
        role="user",
        created_at=datetime.now(timezone.utc),
    )

    app.dependency_overrides[get_current_user] = lambda: mock_profile
    try:
        res = client.get("/api/me")
        assert res.status_code == 200
        data = res.json()
        assert data["id"] == str(user_id)
        assert data["email"] == "founder@launchtwin.com"
        assert data.get("fullName") == "Priya Sharma" or data.get("full_name") == "Priya Sharma"
        assert data["role"] == "user"

        # Also test /api/v1/me alias
        res_v1 = client.get("/api/v1/me")
        assert res_v1.status_code == 200
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_admin_stats_forbidden_for_regular_user():
    """Non-admin authenticated user must receive 403 on admin stats endpoint."""
    user_id = uuid.uuid4()
    regular_user = Profile(
        id=user_id,
        email="user@launchtwin.com",
        full_name="Regular User",
        role="user",
        created_at=datetime.now(timezone.utc),
    )

    app.dependency_overrides[get_current_user] = lambda: regular_user
    try:
        res = client.get("/api/admin/stats/users")
        assert res.status_code == 403
        err_msg = res.json().get("detail") or res.json().get("error", {}).get("message", "")
        assert "Admin privileges required" in err_msg
    finally:
        app.dependency_overrides.pop(get_current_user, None)


def test_admin_stats_success_for_admin_user(db_session):
    """Admin user can view user statistics."""
    admin_id = uuid.uuid4()
    admin_user = Profile(
        id=admin_id,
        email="admin@launchtwin.com",
        full_name="Admin Boss",
        role="admin",
        created_at=datetime.now(timezone.utc),
    )

    # Insert a profile into the test database
    db_session.merge(admin_user)
    db_session.commit()

    app.dependency_overrides[get_current_user] = lambda: admin_user
    app.dependency_overrides[require_admin] = lambda: admin_user
    try:
        res = client.get("/api/admin/stats/users")
        assert res.status_code == 200
        data = res.json()
        assert "total_users" in data
        assert "new_today" in data
        assert "new_last_7_days" in data
        assert "signed_in_today" in data
        assert data["total_users"] >= 1

        # Also test /api/v1/admin/stats/users alias
        res_v1 = client.get("/api/v1/admin/stats/users")
        assert res_v1.status_code == 200
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(require_admin, None)
