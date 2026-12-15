-- V-SURAKSHA migration 019 — Idempotency keys for retryable API operations.
-- Sources: api-contract §11, DOC-14 §7.1. Scoped to (actor, endpoint, key);
-- stores the request digest and a result reference so identical retries return
-- the original outcome and differing payloads are rejected (409).

create table if not exists audit.idempotency_keys (
    id uuid primary key default gen_random_uuid(),
    actor_user_id uuid references identity.profiles (id) on delete cascade,
    endpoint text not null check (char_length(endpoint) between 1 and 160),
    idempotency_key text not null check (char_length(idempotency_key) between 8 and 120),
    request_digest text not null check (request_digest ~ '^[0-9a-f]{64}$'),
    result_reference text,
    created_at timestamptz not null default now(),
    unique (actor_user_id, endpoint, idempotency_key)
);

create index if not exists idx_idempotency_created on audit.idempotency_keys (created_at);

alter table audit.idempotency_keys enable row level security;

-- Service-role only: idempotency records are written by the backend on behalf of
-- the actor (actor_user_id records whose request it was, but clients never query
-- this table directly).
grant select, insert on audit.idempotency_keys to service_role;
