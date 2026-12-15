-- V-SURAKSHA migration 021 — Add updated_at to awareness.quiz_attempts.
-- The touch_updated_at trigger is attached to quiz_attempts (migration 009) but
-- the column was missing, so attempt evaluation (submit) failed. Found by the
-- API integration suite; fixed as a forward migration.

alter table awareness.quiz_attempts
    add column if not exists updated_at timestamptz not null default now();
