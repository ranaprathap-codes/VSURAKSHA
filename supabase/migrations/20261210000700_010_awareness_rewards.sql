-- V-SURAKSHA migration 010 — Awareness: token ledger, badges, leaderboards, rewards.
-- Sources: Database Design V2.0 §11.7-§11.14, DOC-13 §9.2/§9.3, WF-006 §10.5/§11.
-- The ledger is append-only and authoritative; balances are derived. Rewards are
-- idempotent via unique idempotency keys. Awareness tokens never influence
-- certification or research reputation (FR AWR-010 / PRD §9.5).

create schema if not exists awareness;

-- btree_gist supports the leaderboard period overlap exclusion constraint.
create extension if not exists btree_gist;

create table awareness.token_ledger (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references identity.profiles (id) on delete cascade,
    entry_type text not null check (entry_type in ('earn', 'redeem', 'adjustment', 'reversal', 'expiry')),
    amount integer not null check (amount <> 0),
    source_type text not null check (source_type in ('quiz_attempt', 'simulation_completion', 'badge', 'reward_claim', 'admin_adjustment')),
    source_id uuid,
    idempotency_key text not null unique check (char_length(idempotency_key) between 8 and 120),
    reason_code text,
    created_by uuid references identity.profiles (id) on delete set null,
    created_at timestamptz not null default now()
);

create table awareness.badges (
    id uuid primary key default gen_random_uuid(),
    name text not null unique check (char_length(name) between 2 and 80),
    description text not null,
    badge_type text not null default 'achievement'
        check (badge_type in ('achievement', 'streak', 'contribution')),
    criteria jsonb not null default '{}'::jsonb,
    status text not null default 'active' check (status in ('draft', 'active', 'retired')),
    created_at timestamptz not null default now()
);

create table awareness.user_badges (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references identity.profiles (id) on delete cascade,
    badge_id uuid not null references awareness.badges (id) on delete restrict,
    earned_at timestamptz not null default now(),
    source_reference text,
    unique (user_id, badge_id)
);

create table awareness.leaderboard_periods (
    id uuid primary key default gen_random_uuid(),
    period_type text not null default 'weekly' check (period_type in ('weekly')),
    starts_at timestamptz not null,
    ends_at timestamptz not null,
    timezone text not null default 'UTC',
    status text not null default 'open' check (status in ('open', 'frozen', 'reviewed', 'closed')),
    created_at timestamptz not null default now(),
    check (ends_at > starts_at),
    exclude using gist (period_type with =, tstzrange(starts_at, ends_at) with &&)
);

create table awareness.leaderboard_entries (
    id uuid primary key default gen_random_uuid(),
    period_id uuid not null references awareness.leaderboard_periods (id) on delete cascade,
    user_id uuid not null references identity.profiles (id) on delete cascade,
    score integer not null default 0 check (score >= 0),
    rank integer check (rank > 0),
    calculated_at timestamptz not null default now(),
    unique (period_id, user_id)
);

create table awareness.reward_catalog (
    id uuid primary key default gen_random_uuid(),
    name text not null unique check (char_length(name) between 2 and 120),
    description text not null,
    token_cost integer not null check (token_cost >= 0),
    stock_quantity integer not null default 0 check (stock_quantity >= 0),
    status text not null default 'inactive' check (status in ('active', 'inactive', 'exhausted')),
    created_at timestamptz not null default now()
);

create table awareness.reward_claims (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references identity.profiles (id) on delete cascade,
    reward_id uuid not null references awareness.reward_catalog (id) on delete restrict,
    token_cost_snapshot integer not null check (token_cost_snapshot >= 0),
    status text not null default 'pending_review'
        check (status in ('pending_review', 'disqualified', 'approved', 'fulfillment_pending', 'fulfilled', 'rejected')),
    idempotency_key text not null unique check (char_length(idempotency_key) between 8 and 120),
    claimed_at timestamptz not null default now(),
    created_at timestamptz not null default now()
);

create table awareness.reward_fulfillment (
    id uuid primary key default gen_random_uuid(),
    reward_claim_id uuid not null unique references awareness.reward_claims (id) on delete cascade,
    fulfillment_status text not null default 'pending'
        check (fulfillment_status in ('pending', 'shipped', 'delivered', 'cancelled', 'failed')),
    fulfillment_reference_protected text,
    fulfilled_at timestamptz,
    created_at timestamptz not null default now()
);

-- Seed the provisional badge set (PRD §9.3 examples; thresholds provisional per docs).
insert into awareness.badges (name, description, badge_type, criteria) values
    ('first_quiz',        'First successful quiz',            'achievement', '{"passed_quizzes": 1}'),
    ('five_quizzes',      'Five successful quizzes',          'achievement', '{"passed_quizzes": 5}'),
    ('twenty_quizzes',    'Twenty successful quizzes',        'achievement', '{"passed_quizzes": 20}'),
    ('seven_day_streak',  'Seven-day learning streak',        'streak',      '{"streak_days": 7}'),
    ('thirty_day_streak', 'Thirty-day learning streak',       'streak',      '{"streak_days": 30}');

-- The ledger is append-only: SELECT for owners (RLS), writes via service role only.
grant select on awareness.token_ledger, awareness.user_badges, awareness.reward_claims to authenticated;
grant select on awareness.badges, awareness.reward_catalog, awareness.leaderboard_periods, awareness.leaderboard_entries to anon, authenticated;
grant all on all tables in schema awareness to service_role;
