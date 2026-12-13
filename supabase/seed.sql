-- V-SURAKSHA seed — DEVELOPMENT ONLY (supabase/config.jsonc db.seed.sql_paths).
-- Synthetic, clearly fictional data. Never seed real victim data, production
-- credentials, live malicious URLs or real company confidential data (DOC-13 §17).
-- Demo data must remain visibly labelled in the UI (uidesign §5.3).

-- Demo identities (auth.users rows are created directly for local development only;
-- GoTrue manages this table in normal operation).
insert into auth.users (id, email, created_at) values
    ('11111111-1111-4111-8111-111111111111', 'demo-alice@example.com', now()),
    ('22222222-2222-4222-8222-222222222222', 'demo-bob@example.com',   now())
on conflict (id) do nothing;

insert into identity.profiles (id, display_name, username, bio) values
    ('11111111-1111-4111-8111-111111111111', 'Demo Alice', 'demo_alice', 'Synthetic demo profile.'),
    ('22222222-2222-4222-8222-222222222222', 'Demo Bob',   'demo_bob',   'Synthetic demo profile.')
on conflict (id) do nothing;

insert into identity.user_roles (user_id, role_id)
select '11111111-1111-4111-8111-111111111111', id from identity.roles where role_key = 'registered_user'
on conflict do nothing;

-- Demo organizations (fictitious; names must never match real companies).
insert into enterprise.organizations (id, legal_name, display_name, organization_status, verification_status, country_code) values
    ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'Demo Fintech One (synthetic)', 'Demo Fintech One', 'verified', 'verified', 'IN'),
    ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'Demo Fintech Two (synthetic)', 'Demo Fintech Two', 'verified', 'verified', 'IN')
on conflict (id) do nothing;

insert into enterprise.organization_members (organization_id, user_id, membership_role, membership_status, joined_at) values
    ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', '11111111-1111-4111-8111-111111111111', 'owner',   'active', now()),
    ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', '22222222-2222-4222-8222-222222222222', 'owner',   'active', now())
on conflict do nothing;

-- Demo reports (private; synthetic content only).
insert into network.reports (id, reporter_user_id, category, title, description, channel, is_ongoing) values
    ('cccccccc-cccc-4ccc-8ccc-cccccccccccc', '11111111-1111-4111-8111-111111111111',
     'upi_payment_fraud', 'DEMO: suspicious payment collect request',
     'DEMO DATA — synthetic description of a fictional payment collect request used for development fixtures only. No real incident is described here.',
     'messaging_application', 'no')
on conflict (id) do nothing;

-- Demo public threat (verified + published so it appears in public feeds, labelled DEMO).
insert into network.threats (id, title, summary, threat_type, severity, confidence, verification_status, publication_status, first_observed_at, last_observed_at) values
    ('dddddddd-dddd-4ddd-8ddd-dddddddddddd', 'DEMO: fake payment-support callback pattern',
     'DEMO DATA — synthetic threat pattern used to demonstrate the public feed. Fictional content; not real intelligence.',
     'impersonation', 'medium', 60.00, 'verified', 'public', now() - interval '7 days', now())
on conflict (id) do nothing;

-- Demo awareness content + standard 5-question quiz (fictional).
insert into awareness.articles (id, title, slug, summary, content, category, status, author_id, published_at) values
    ('eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', 'DEMO: Spotting payment-request scams',
     'demo-payment-request-scams',
     'DEMO DATA — synthetic awareness article for development.',
     '# Demo article

This is **synthetic demo content** used for development. It teaches how fictional
payment-request scams work and how to respond safely. Do not mistake it for live
intelligence.',
     'upi_payment_fraud', 'published', '11111111-1111-4111-8111-111111111111', now())
on conflict (id) do nothing;

insert into awareness.quizzes (id, article_id, title, question_count, pass_percentage, status) values
    ('ffffffff-ffff-4fff-8fff-ffffffffffff', 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee',
     'DEMO: Payment-request scam check', 5, 80.00, 'published')
on conflict (id) do nothing;

-- Demo public educational simulation scenario.
insert into lab.scenarios (id, scenario_key, scenario_version, scenario_type, title, description, objective, difficulty, is_published) values
    ('abababab-abab-4bab-8bab-abababababab', 'demo_fake_support_call', 1, 'public_educational',
     'DEMO: The urgent support callback',
     'DEMO DATA — fictional scenario where a caller claims to be payment support and pressures the user to approve a collect request.',
     'Recognize urgency pressure and avoid approving unexpected payment requests.',
     'easy', true)
on conflict (id) do nothing;
