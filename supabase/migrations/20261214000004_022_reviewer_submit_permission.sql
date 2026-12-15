-- V-SURAKSHA migration 022 — Grant report.create to reviewer roles.
-- Sources: VS-SEC-005 §6.2 permission matrix (Submit report: Moderator = Yes,
-- Security analyst = Yes), as corrected by decision D-003. The seed in migration
-- 001 granted report.create only to registered_user/platform_admin; this forward
-- migration completes the matrix for staff roles.

insert into identity.role_permissions (role_id, permission_id)
select r.id, p.id
from identity.roles r
join identity.permissions p on p.permission_key = 'report.create'
where r.role_key in ('moderator', 'security_analyst')
on conflict do nothing;
