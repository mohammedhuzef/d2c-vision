"""Fix auth.users trigger and backfill missing profiles

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-24 23:30:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # 1. Update the trigger function with robust conflict handling and secure search_path
        op.execute(
            """
            CREATE OR REPLACE FUNCTION public.handle_new_user()
            RETURNS TRIGGER
            LANGUAGE plpgsql
            SECURITY DEFINER
            SET search_path = public, pg_temp
            AS $$
            BEGIN
                INSERT INTO public.profiles (id, email, full_name, role, created_at)
                VALUES (
                    NEW.id,
                    NEW.email,
                    COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', ''),
                    'user',
                    COALESCE(NEW.created_at, NOW())
                )
                ON CONFLICT (id) DO UPDATE
                SET 
                    email = EXCLUDED.email,
                    full_name = CASE 
                        WHEN EXCLUDED.full_name IS NOT NULL AND EXCLUDED.full_name <> '' THEN EXCLUDED.full_name 
                        ELSE public.profiles.full_name 
                    END;
                RETURN NEW;
            EXCEPTION
                WHEN OTHERS THEN
                    RAISE WARNING 'handle_new_user trigger error for user %: %', NEW.id, SQLERRM;
                    RETURN NEW;
            END;
            $$;
            """
        )

        # 2. Ensure trigger exists on auth.users
        op.execute(
            """
            DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
            CREATE TRIGGER on_auth_user_created
                AFTER INSERT ON auth.users
                FOR EACH ROW
                EXECUTE FUNCTION public.handle_new_user();
            """
        )

        # 3. Backfill all existing auth.users into public.profiles
        op.execute(
            """
            INSERT INTO public.profiles (id, email, full_name, role, created_at)
            SELECT 
                u.id, 
                u.email, 
                COALESCE(u.raw_user_meta_data->>'full_name', u.raw_user_meta_data->>'name', ''), 
                'user',
                COALESCE(u.created_at, NOW())
            FROM auth.users u
            ON CONFLICT (id) DO UPDATE
            SET 
                email = EXCLUDED.email,
                full_name = CASE 
                    WHEN EXCLUDED.full_name IS NOT NULL AND EXCLUDED.full_name <> '' THEN EXCLUDED.full_name 
                    ELSE public.profiles.full_name 
                END;
            """
        )
    else:
        # SQLite dialect for local test suite - no-op since auth.users is mock
        pass


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # Revert back to 0005 version of handle_new_user
        op.execute(
            """
            CREATE OR REPLACE FUNCTION public.handle_new_user()
            RETURNS TRIGGER
            LANGUAGE plpgsql
            SECURITY DEFINER SET search_path = public
            AS $$
            BEGIN
                INSERT INTO public.profiles (id, email, full_name, role)
                VALUES (
                    NEW.id,
                    NEW.email,
                    COALESCE(NEW.raw_user_meta_data->>'full_name', NEW.raw_user_meta_data->>'name', ''),
                    'user'
                )
                ON CONFLICT (id) DO NOTHING;
                RETURN NEW;
            END;
            $$;
            """
        )
    else:
        pass
