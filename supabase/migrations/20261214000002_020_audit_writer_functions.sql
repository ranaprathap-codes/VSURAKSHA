-- V-SURAKSHA migration 020 — SECURITY DEFINER audit/outbox writers + idempotency.
-- Sources: DOC-13 §12/§15.2, WF-006 §21, VS-SEC-005 §13, DOC-14 §7.1.
--
-- User-context transactions run under `authenticated`, which has NO grants on the
-- audit schema (deny by default). Backend services still must record audit events
-- and outbox rows atomically with domain changes, so these definer's-rights
-- functions perform the writes with server-side validation:
--   * actions/event types are checked against fixed allowlists,
--   * search_path is pinned, fully qualified, no dynamic SQL,
--   * EXECUTE is revoked from PUBLIC and granted to the API roles only.
-- The tables keep RLS enabled with no client policies: SELECT/UPDATE/DELETE
-- remain impossible for anon/authenticated.

create schema if not exists audit;

-- ------------------------------------------------------------- audit events --

create or replace function audit.write_event(
    p_actor_user_id uuid,
    p_actor_type text,
    p_action text,
    p_outcome text,
    p_organization_id uuid,
    p_resource_type text,
    p_resource_id uuid,
    p_request_id text,
    p_reason_code text,
    p_event_metadata jsonb
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_allowed text[] := array[
        'report.submitted', 'report.updated', 'evidence.requested', 'evidence.completed',
        'review.case_opened', 'review.decision_recorded', 'review.publication_approved',
        'appeal.submitted', 'awareness.attempt_evaluated', 'token.earned',
        'org.member_invited', 'org.member_role_changed', 'org.member_removed',
        'assessment.requested', 'assessment.scope_approved'
    ];
    v_allowed_types text[] := array['user', 'service', 'agent', 'system'];
    v_allowed_outcomes text[] := array['success', 'failure', 'denied'];
    v_id uuid;
begin
    if not (p_action = any (v_allowed)) then
        raise exception 'audit action not in catalogue: %', p_action
            using errcode = 'check_violation';
    end if;
    if not (p_actor_type = any (v_allowed_types)) then
        raise exception 'actor_type not allowed: %', p_actor_type
            using errcode = 'check_violation';
    end if;
    if not (p_outcome = any (v_allowed_outcomes)) then
        raise exception 'outcome not allowed: %', p_outcome
            using errcode = 'check_violation';
    end if;

    insert into audit.audit_events
        (actor_user_id, actor_type, organization_id, action, resource_type,
         resource_id, request_id, outcome, reason_code, event_metadata)
    values
        (p_actor_user_id, p_actor_type, p_organization_id, p_action, p_resource_type,
         p_resource_id, p_request_id, p_outcome, p_reason_code,
         coalesce(p_event_metadata, '{}'::jsonb))
    returning id into v_id;
    return v_id;
end;
$$;

-- ----------------------------------------------------- transactional outbox --

create or replace function audit.write_outbox_event(
    p_event_type text,
    p_aggregate_type text,
    p_aggregate_id uuid,
    p_payload jsonb
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_id uuid;
begin
    if char_length(p_event_type) < 3 or char_length(p_event_type) > 120 then
        raise exception 'event_type length out of range' using errcode = 'check_violation';
    end if;
    insert into audit.transactional_outbox
        (event_type, aggregate_type, aggregate_id, payload)
    values
        (p_event_type, p_aggregate_type, p_aggregate_id, coalesce(p_payload, '{}'::jsonb))
    returning id into v_id;
    return v_id;
end;
$$;

-- ------------------------------------------------------------- idempotency --

-- Lookup only (no write): returns the stored digest/reference for a key, if any.
-- Completed reservations only — failed attempts roll back with their transaction.
create or replace function audit.lookup_idempotency(
    p_actor_user_id uuid,
    p_endpoint text,
    p_idempotency_key text
)
returns table (request_digest text, result_reference text)
language sql
security definer
set search_path = ''
as $$
    select i.request_digest, i.result_reference
    from audit.idempotency_keys i
    where i.actor_user_id = p_actor_user_id
      and i.endpoint = p_endpoint
      and i.idempotency_key = p_idempotency_key
$$;

-- Reserve a key for a digest. Returns the stored result reference when the key
-- exists (NULL reference possible), NULL when newly reserved. Raises on digest
-- mismatch (key reuse with a different payload).
create or replace function audit.reserve_idempotency(
    p_actor_user_id uuid,
    p_endpoint text,
    p_idempotency_key text,
    p_request_digest text
)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
    v_digest text;
    v_reference text;
begin
    select i.request_digest, i.result_reference
    into v_digest, v_reference
    from audit.idempotency_keys i
    where i.actor_user_id = p_actor_user_id
      and i.endpoint = p_endpoint
      and i.idempotency_key = p_idempotency_key;

    if v_digest is not null then
        if v_digest <> p_request_digest then
            raise exception 'IDEMPOTENCY_KEY_REUSED'
                using errcode = 'unique_violation';
        end if;
        return v_reference;
    end if;

    begin
        insert into audit.idempotency_keys
            (actor_user_id, endpoint, idempotency_key, request_digest)
        values (p_actor_user_id, p_endpoint, p_idempotency_key, p_request_digest);
        return null;
    exception
        when unique_violation then
            select i.request_digest, i.result_reference
            into v_digest, v_reference
            from audit.idempotency_keys i
            where i.actor_user_id = p_actor_user_id
              and i.endpoint = p_endpoint
              and i.idempotency_key = p_idempotency_key;
            if v_digest <> p_request_digest then
                raise exception 'IDEMPOTENCY_KEY_REUSED'
                    using errcode = 'unique_violation';
            end if;
            return v_reference;
    end;
end;
$$;

-- Complete a reservation with the result reference (idempotent; first writer wins).
create or replace function audit.complete_idempotency(
    p_actor_user_id uuid,
    p_endpoint text,
    p_idempotency_key text,
    p_result_reference text
)
returns void
language sql
security definer
set search_path = ''
as $$
    update audit.idempotency_keys
    set result_reference = p_result_reference
    where actor_user_id = p_actor_user_id
      and endpoint = p_endpoint
      and idempotency_key = p_idempotency_key
      and result_reference is null
$$;

revoke all on function
    audit.write_event(uuid, text, text, text, uuid, text, uuid, text, text, jsonb),
    audit.write_outbox_event(text, text, uuid, jsonb),
    audit.lookup_idempotency(uuid, text, text),
    audit.reserve_idempotency(uuid, text, text, text),
    audit.complete_idempotency(uuid, text, text, text)
from public;

grant execute on function
    audit.write_event(uuid, text, text, text, uuid, text, uuid, text, text, jsonb),
    audit.write_outbox_event(text, text, uuid, jsonb),
    audit.lookup_idempotency(uuid, text, text),
    audit.reserve_idempotency(uuid, text, text, text),
    audit.complete_idempotency(uuid, text, text, text)
to anon, authenticated, service_role;

grant usage on schema audit to anon, authenticated, service_role;
