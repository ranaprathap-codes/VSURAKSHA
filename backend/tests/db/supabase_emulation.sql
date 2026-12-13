-- Local Supabase emulation for database tests ONLY.
-- Provides the Supabase-managed pieces that migrations assume exist:
--   * auth schema: users table, auth.uid(), auth.role()  (JWT claims via GUC)
--   * API roles:   anon / authenticated / service_role (service_role BYPASSRLS)
--   * storage schema: buckets + objects + helper functions
-- On the real Supabase project these already exist and this file is NOT applied.
-- auth.uid() mirrors Supabase: reads request.jwt.claims GUC, which tests set per
-- transaction with set_config(..., is_local => true).

create schema if not exists auth;

create table if not exists auth.users (
    id uuid primary key,
    email text,
    created_at timestamptz not null default now()
);

create or replace function auth.uid()
returns uuid
language sql
stable
as $$
    select nullif(current_setting('request.jwt.claims', true)::jsonb ->> 'sub', '')::uuid
$$;

create or replace function auth.role()
returns text
language sql
stable
as $$
    select coalesce(nullif(current_setting('request.jwt.claims', true)::jsonb ->> 'role', ''), 'anon')
$$;

do $$
begin
    if not exists (select 1 from pg_roles where rolname = 'anon') then
        create role anon nologin noinherit;
    end if;
    if not exists (select 1 from pg_roles where rolname = 'authenticated') then
        create role authenticated nologin noinherit;
    end if;
    if not exists (select 1 from pg_roles where rolname = 'service_role') then
        create role service_role nologin noinherit bypassrls;
    end if;
end
$$;

grant usage on schema auth to anon, authenticated, service_role;
grant execute on function auth.uid(), auth.role() to anon, authenticated, service_role;
-- Test-harness convenience: the backend service provisions identities directly in
-- the emulation (on hosted Supabase this flows through GoTrue's admin API instead).
grant select, insert, update, delete on auth.users to service_role;

create schema if not exists storage;

create table if not exists storage.buckets (
    id text primary key,
    name text,
    public boolean not null default false,
    created_at timestamptz not null default now()
);

create table if not exists storage.objects (
    id uuid primary key default gen_random_uuid(),
    bucket_id text references storage.buckets (id) on delete cascade,
    name text not null,
    owner uuid,
    owner_id text,
    created_at timestamptz not null default now(),
    unique (bucket_id, name)
);

create or replace function storage.filename(p_name text)
returns text
language sql
immutable
as $$
    select (string_to_array(p_name, '/'))[array_length(string_to_array(p_name, '/'), 1)]
$$;

create or replace function storage.foldername(p_name text)
returns text[]
language sql
immutable
as $$
    select (string_to_array(p_name, '/'))[1:array_length(string_to_array(p_name, '/'), 1) - 1]
$$;

grant usage on schema storage to anon, authenticated, service_role;
grant select on storage.buckets to anon, authenticated, service_role;
grant select, insert, update, delete on storage.objects to anon, authenticated, service_role;
