"""Add profiles table, RLS, and auth.users trigger

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-24 16:35:00.000000

"""
from typing import Sequence, Union

from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        # 1. Create public.profiles referencing auth.users(id)
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS public.profiles (
                id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
                email TEXT,
                full_name TEXT,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
            """
        )

        # 2. Enable Row Level Security
        op.execute("ALTER TABLE public.profiles ENABLE ROW LEVEL SECURITY;")

        # 3. Create RLS policy for authenticated user to select only their own row
        op.execute(
            """
            DROP POLICY IF EXISTS "Users can select own profile" ON public.profiles;
            CREATE POLICY "Users can select own profile"
                ON public.profiles
                FOR SELECT
                TO authenticated
                USING (auth.uid() = id);
            """
        )

        # 4. Trigger function on auth.users (after insert) to auto-insert profile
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

        op.execute(
            """
            DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;
            CREATE TRIGGER on_auth_user_created
                AFTER INSERT ON auth.users
                FOR EACH ROW
                EXECUTE FUNCTION public.handle_new_user();
            """
        )

        # 5. Backfill existing auth.users into public.profiles
        op.execute(
            """
            INSERT INTO public.profiles (id, email, full_name, role)
            SELECT id, email, COALESCE(raw_user_meta_data->>'full_name', raw_user_meta_data->>'name', ''), 'user'
            FROM auth.users
            ON CONFLICT (id) DO NOTHING;
            """
        )
    else:
        # SQLite dialect for local test suite
        op.execute(
            """
            CREATE TABLE IF NOT EXISTS profiles (
                id VARCHAR(36) PRIMARY KEY,
                email TEXT,
                full_name TEXT,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS on_auth_user_created ON auth.users;")
        op.execute("DROP FUNCTION IF EXISTS public.handle_new_user();")
        op.execute("DROP POLICY IF EXISTS \"Users can select own profile\" ON public.profiles;")
        op.execute("DROP TABLE IF EXISTS public.profiles CASCADE;")
    else:
        op.execute("DROP TABLE IF EXISTS profiles;")
