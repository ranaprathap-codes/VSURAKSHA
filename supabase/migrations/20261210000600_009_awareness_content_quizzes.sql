-- V-SURAKSHA migration 009 — Awareness: articles, quizzes, questions, options,
-- attempts and answers. Sources: Database Design V2.0 §11.1-§11.6, WF-006 §10,
-- DOC-13 §9.1. Standard quiz: 5 questions, pass = 4/5 (80%), enforced by data
-- conventions; the authoritative grading is server-side.

create schema if not exists awareness;
grant usage on schema awareness to anon, authenticated, service_role;

create table awareness.articles (
    id uuid primary key default gen_random_uuid(),
    title text not null check (char_length(trim(title)) between 5 and 200),
    slug text not null unique check (slug ~ '^[a-z0-9-]{3,120}$'),
    summary text check (char_length(summary) <= 500),
    content text not null,
    category text not null,
    status text not null default 'draft'
        check (status in ('draft', 'editorial_review', 'revision_required', 'approved', 'published', 'updated', 'archived')),
    author_id uuid references identity.profiles (id) on delete set null,
    published_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    check (published_at is null or status in ('published', 'updated'))
);

create table awareness.quizzes (
    id uuid primary key default gen_random_uuid(),
    article_id uuid not null references awareness.articles (id) on delete cascade,
    title text not null check (char_length(title) between 3 and 200),
    question_count integer not null default 5 check (question_count between 1 and 20),
    pass_percentage numeric(5,2) not null default 80.00 check (pass_percentage between 0 and 100),
    status text not null default 'draft' check (status in ('draft', 'published', 'retired')),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table awareness.questions (
    id uuid primary key default gen_random_uuid(),
    quiz_id uuid not null references awareness.quizzes (id) on delete cascade,
    question_text text not null check (char_length(question_text) between 5 and 2000),
    explanation text check (char_length(explanation) <= 2000),
    difficulty text not null default 'medium' check (difficulty in ('easy', 'medium', 'hard')),
    status text not null default 'active' check (status in ('draft', 'active', 'retired')),
    created_at timestamptz not null default now(),
    unique (quiz_id, id)
);

-- is_correct is deliberately hidden from all client-facing roles: the answer key
-- never leaves the server (api-contract §9.7, screen §7.8). Only the service role
-- reads this table to grade attempts.
create table awareness.question_options (
    id uuid primary key default gen_random_uuid(),
    question_id uuid not null references awareness.questions (id) on delete cascade,
    option_text text not null check (char_length(option_text) between 1 and 1000),
    is_correct boolean not null default false,
    created_at timestamptz not null default now(),
    unique (question_id, id)
);

create table awareness.quiz_attempts (
    id uuid primary key default gen_random_uuid(),
    quiz_id uuid not null references awareness.quizzes (id) on delete cascade,
    user_id uuid not null references identity.profiles (id) on delete cascade,
    attempt_number integer not null default 1 check (attempt_number between 1 and 100),
    question_order jsonb,
    started_at timestamptz not null default now(),
    submitted_at timestamptz,
    correct_count integer check (correct_count between 0 and 1000),
    total_count integer check (total_count between 1 and 1000),
    percentage numeric(5,2) check (percentage between 0 and 100),
    passed boolean,
    status text not null default 'created'
        check (status in ('created', 'in_progress', 'submitted', 'evaluated', 'passed', 'failed', 'expired', 'abandoned')),
    created_at timestamptz not null default now(),
    unique (quiz_id, user_id, attempt_number),
    check (submitted_at is null or submitted_at >= started_at)
);

create table awareness.quiz_attempt_answers (
    id uuid primary key default gen_random_uuid(),
    attempt_id uuid not null references awareness.quiz_attempts (id) on delete cascade,
    question_id uuid not null references awareness.questions (id) on delete cascade,
    selected_option_id uuid not null references awareness.question_options (id) on delete cascade,
    is_correct boolean,
    answered_at timestamptz not null default now(),
    unique (attempt_id, question_id),
    -- The selected option MUST belong to the referenced question (composite FK).
    foreign key (question_id, selected_option_id)
        references awareness.question_options (question_id, id) on delete cascade
);

create trigger touch_updated_at before update on awareness.articles
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on awareness.quizzes
    for each row execute function shared.touch_updated_at();
create trigger touch_updated_at before update on awareness.quiz_attempts
    for each row execute function shared.touch_updated_at();

-- Published content is public (RLS in migration 017); the answer key (options) is
-- service-only at the grant level — the strongest available DB boundary.
grant select on awareness.articles, awareness.quizzes, awareness.questions to anon, authenticated;
grant select, insert, update on awareness.quiz_attempts to authenticated;
grant select, insert on awareness.quiz_attempt_answers to authenticated;
grant all on all tables in schema awareness to service_role;
