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
select uid, r.id
from (values
    ('11111111-1111-4111-8111-111111111111'::uuid),
    ('22222222-2222-4222-8222-222222222222'::uuid)
) as u(uid)
cross join identity.roles r
where r.role_key = 'registered_user'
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

-- Demo Scam Solution Exchange fixtures (strictly synthetic, labelled DEMO DATA).
insert into network.exchange_cases (id, report_id, workflow_stage, assigned_organization_id, sanitized_case_brief, reported_at) values
    ('12121212-1212-4121-8121-121212121212', 'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
     'reported', null,
     'DEMO DATA — sanitized summary of a synthetic payment collect request report.', now())
on conflict (id) do nothing;

insert into network.scam_solutions (
    id, threat_id, category, source_type, solution_type, submitted_by, submitter_role_label,
    organization_id, title, summary, recovery_steps, prevention_steps, corrective_actions,
    sanitized_public_title, sanitized_public_summary, contains_sensitive_claims,
    requires_human_review, verification_status, publication_status, verified_at, published_at,
    current_version, rating_count, rating_sum, average_rating, helpful_count, is_demo
) values
    ('34343434-3434-4343-8343-343434343434', 'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
     'impersonation', 'organization_verified', 'recovery_guidance', '11111111-1111-4111-8111-111111111111', 'organization_member',
     'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
     'DEMO: Official callback verification & collect-request freeze',
     'DEMO DATA — Verified guidance from Demo Fintech One on stopping fake support callback scams and freezing unauthorized collect requests.',
     '["Freeze instant collect approvals inside the official app security tab.", "Capture the transaction reference ID and contact official in-app support within 15 minutes.", "File a dispute through the verified helpline listed on the official bank card."]'::jsonb,
     '["Never approve a collect request to receive a refund.", "Verify caller identity exclusively through an in-app callback challenge."]'::jsonb,
     '["Deployed automatic collect-request cool-off alerts for flagged callback numbers.", "Added explicit warning banner before approving high-value collect requests."]'::jsonb,
     'DEMO: Official callback verification & collect-request freeze',
     'DEMO DATA — Verified guidance from Demo Fintech One on stopping fake support callback scams and freezing unauthorized collect requests.',
     false, true, 'verified', 'published', now() - interval '2 days', now() - interval '1 day',
     1, 1, 5, 5.00, 1, true),
    ('56565656-5656-4565-8565-565656565656', 'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
     'upi_payment_fraud', 'community_suggestion', 'community_workaround', '22222222-2222-4222-8222-222222222222', 'researcher',
     null,
     'DEMO: Community checklist for spotting spoofed support numbers',
     'DEMO DATA — Community-submitted verification checklist for distinguishing genuine customer care lines from spoofed VoIP callbacks.',
     '["Disconnect immediately and dial the number printed on the back of your payment card.", "Check recent SMS headers for short-code mismatch before taking action."]'::jsonb,
     '["Enable transaction SMS alerts for all accounts.", "Disable remote screen-sharing permissions on mobile devices."]'::jsonb,
     '[]'::jsonb,
     'DEMO: Community checklist for spotting spoofed support numbers',
     'DEMO DATA — Community-submitted verification checklist for distinguishing genuine customer care lines from spoofed VoIP callbacks.',
     false, true, 'verified', 'published', now() - interval '1 day', now() - interval '12 hours',
     1, 1, 4, 4.00, 1, true)
on conflict (id) do nothing;

insert into network.solution_revisions (
    id, solution_id, version_number, revision_type, title, summary,
    recovery_steps, prevention_steps, corrective_actions, change_reason,
    review_status, submitted_by, reviewed_at, published_at
) values
    ('78787878-7878-4787-8787-787878787878', '34343434-3434-4343-8343-343434343434',
     1, 'initial',
     'DEMO: Official callback verification & collect-request freeze',
     'DEMO DATA — Verified guidance from Demo Fintech One on stopping fake support callback scams and freezing unauthorized collect requests.',
     '["Freeze instant collect approvals inside the official app security tab.", "Capture the transaction reference ID and contact official in-app support within 15 minutes.", "File a dispute through the verified helpline listed on the official bank card."]'::jsonb,
     '["Never approve a collect request to receive a refund.", "Verify caller identity exclusively through an in-app callback challenge."]'::jsonb,
     '["Deployed automatic collect-request cool-off alerts for flagged callback numbers.", "Added explicit warning banner before approving high-value collect requests."]'::jsonb,
     'Initial demo publication for Scam Solution Exchange.', 'approved',
     '11111111-1111-4111-8111-111111111111', now() - interval '2 days', now() - interval '1 day'),
    ('90909090-9090-4909-8909-909090909090', '56565656-5656-4565-8565-565656565656',
     1, 'initial',
     'DEMO: Community checklist for spotting spoofed support numbers',
     'DEMO DATA — Community-submitted verification checklist for distinguishing genuine customer care lines from spoofed VoIP callbacks.',
     '["Disconnect immediately and dial the number printed on the back of your payment card.", "Check recent SMS headers for short-code mismatch before taking action."]'::jsonb,
     '["Enable transaction SMS alerts for all accounts.", "Disable remote screen-sharing permissions on mobile devices."]'::jsonb,
     '[]'::jsonb,
     'Initial community demo publication.', 'approved',
     '22222222-2222-4222-8222-222222222222', now() - interval '1 day', now() - interval '12 hours')
on conflict (id) do nothing;

insert into network.solution_ratings (id, solution_id, user_id, rating, is_helpful, feedback_note) values
    ('13131313-1313-4131-8131-131313131313', '34343434-3434-4343-8343-343434343434', '22222222-2222-4222-8222-222222222222', 5, true, 'DEMO DATA — Clear recovery steps.'),
    ('14141414-1414-4141-8141-141414141414', '56565656-5656-4565-8565-565656565656', '11111111-1111-4111-8111-111111111111', 4, true, 'DEMO DATA — Practical checklist.')
on conflict (id) do nothing;

insert into network.solution_comments (id, solution_id, author_id, body, moderation_status) values
    ('15151515-1515-4151-8151-151515151515', '34343434-3434-4343-8343-343434343434',
     '22222222-2222-4222-8222-222222222222',
     'DEMO DATA — Confirmed that checking the in-app support tab immediately identifies fake callbacks.',
     'approved')
on conflict (id) do nothing;
