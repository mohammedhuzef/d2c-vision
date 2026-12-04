"""API endpoints for User Authentication profile and Admin User Statistics."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.auth.dependencies import get_current_user, require_admin
from backend.app.core.database import get_db
from backend.app.models.profile import Profile
from backend.app.schemas.profile import ProfileResponse, UserStatsResponse

router = APIRouter(tags=["Auth & Users"])


@router.get("/me", response_model=ProfileResponse, summary="Get current user profile")
def get_me(current_user: Profile = Depends(get_current_user)):
    """Returns the authenticated user's profile."""
    return current_user


@router.get(
    "/admin/stats/users",
    response_model=UserStatsResponse,
    summary="User registration and activity statistics (Admin only)",
)
def get_user_stats(
    admin: Profile = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Returns user registration and activity stats by querying auth.users."""
    if db.bind.dialect.name == "postgresql":
        row = db.execute(
            text(
                """
                SELECT
                    COUNT(*) AS total_users,
                    COUNT(*) FILTER (WHERE created_at >= (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::date) AS new_today,
                    COUNT(*) FILTER (WHERE created_at >= (CURRENT_TIMESTAMP AT TIME ZONE 'UTC') - INTERVAL '7 days') AS new_last_7_days,
                    COUNT(*) FILTER (WHERE last_sign_in_at >= (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::date) AS signed_in_today
                FROM auth.users
                WHERE email_confirmed_at IS NOT NULL
                """
            )
        ).mappings().one()

        return UserStatsResponse(
            total_users=row["total_users"] or 0,
            new_today=row["new_today"] or 0,
            new_last_7_days=row["new_last_7_days"] or 0,
            signed_in_today=row["signed_in_today"] or 0,
        )
    else:
        # SQLite dialect fallback for isolated test suites
        row = db.execute(
            text(
                """
                SELECT
                    COUNT(*) AS total_users,
                    SUM(CASE WHEN created_at >= date('now') THEN 1 ELSE 0 END) AS new_today,
                    SUM(CASE WHEN created_at >= date('now', '-7 days') THEN 1 ELSE 0 END) AS new_last_7_days,
                    0 AS signed_in_today
                FROM profiles
                """
            )
        ).mappings().one()

        return UserStatsResponse(
            total_users=row["total_users"] or 0,
            new_today=row["new_today"] or 0,
            new_last_7_days=row["new_last_7_days"] or 0,
            signed_in_today=row["signed_in_today"] or 0,
        )
