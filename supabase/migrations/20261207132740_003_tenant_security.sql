-- V-SURAKSHA migration 003 — tenant security: authorization helpers + RLS for
-- identity and enterprise schemas.
-- Sources: VS-SEC-005 §7, DOC-13 §15, canonical-register §4.
--
-- SECURITY DEFINER helpers are owned by the migration owner (postgres on Supabase),
-- which bypasses RLS as table owner. This prevents recursive policy evaluation on
-- enterprise.organization_members. Each helper pins an empty search_path, is fully
-- qualified, and is revoked from PUBLIC per DOC-13 §15.2.

create or replace function identity.has_global_role(p_role_key text)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from identity.user_roles ur
        join identity.roles r on r.id = ur.role_id
        where ur.user_id = auth.uid()
          and r.role_key = p_role_key
          and ur.revoked_at is null
          and (ur.expires_at is null or ur.expires_at > now())
    );
$$;

create or replace function identity.is_active_org_member(p_organization_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from enterprise.organization_members om
        where om.organization_id = p_organization_id
          and om.user_id = auth.uid()
          and om.membership_status = 'active'
    );
$$;

create or replace function identity.has_org_role(
    p_organization_id uuid,
    p_roles text[]
)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
    select exists (
        select 1
        from enterprise.organization_members om
        where om.organization_id = p_organization_id
          and om.user_id = auth.uid()
          and om.membership_status = 'active'
          and om.membership_role = any (p_roles)
    );
$$;

revoke all on function
    identity.has_global_role(text),
    identity.is_active_org_member(uuid),
    identity.has_org_role(uuid, text[])
from public;

grant execute on function
    identity.has_global_role(text),
    identity.is_active_org_member(uuid),
    identity.has_org_role(uuid, text[])
to anon, authenticated, service_role;

-- ------------------------------------------------------------ RLS: identity --

alter table identity.profiles         enable row level security;
alter table identity.roles            enable row level security;
alter table identity.permissions      enable row level security;
alter table identity.role_permissions enable row level security;
alter table identity.user_roles       enable row level security;

-- Profiles expose public fields only (email/credentials live in auth.users).
create policy profiles_public_read on identity.profiles
    for select to anon, authenticated using (true);
create policy profiles_self_insert on identity.profiles
    for insert to authenticated with check (id = auth.uid());
create policy profiles_self_update on identity.profiles
    for update to authenticated using (id = auth.uid()) with check (id = auth.uid());

create policy roles_read on identity.roles
    for select to authenticated using (true);
create policy permissions_read on identity.permissions
    for select to authenticated using (true);
create policy role_permissions_read on identity.role_permissions
    for select to authenticated using (true);

-- Users may see their own role assignments; platform admins may audit all.
create policy user_roles_read on identity.user_roles
    for select to authenticated
    using (user_id = auth.uid() or identity.has_global_role('platform_admin'));
-- Role assignment/revocation is a privileged backend operation (service role only);
-- no INSERT/UPDATE/DELETE policies exist for anon or authenticated by design.

-- ---------------------------------------------------------- RLS: enterprise --

alter table enterprise.organizations         enable row level security;
alter table enterprise.internal_incidents    enable row level security;
alter table enterprise.organization_members  enable row level security;
alter table enterprise.organization_invites  enable row level security;
alter table enterprise.enterprise_settings   enable row level security;

create policy organizations_member_read on enterprise.organizations
    for select to authenticated
    using (identity.is_active_org_member(id) or identity.has_global_role('platform_admin'));
create policy organizations_admin_update on enterprise.organizations
    for update to authenticated
    using (identity.has_org_role(id, array['owner', 'admin']))
    with check (identity.has_org_role(id, array['owner', 'admin']));

create policy internal_incidents_member_read on enterprise.internal_incidents
    for select to authenticated
    using (identity.is_active_org_member(organization_id));
create policy internal_incidents_analyst_write on enterprise.internal_incidents
    for insert to authenticated
    with check (identity.has_org_role(organization_id, array['owner', 'admin', 'analyst']));
create policy internal_incidents_analyst_update on enterprise.internal_incidents
    for update to authenticated
    using (identity.has_org_role(organization_id, array['owner', 'admin', 'analyst']))
    with check (identity.has_org_role(organization_id, array['owner', 'admin', 'analyst']));

-- Membership listing: members see their org roster; users see their own rows.
create policy organization_members_read on enterprise.organization_members
    for select to authenticated
    using (
        user_id = auth.uid()
        or identity.is_active_org_member(organization_id)
        or identity.has_global_role('platform_admin')
    );
create policy organization_members_admin_write on enterprise.organization_members
    for insert to authenticated
    with check (identity.has_org_role(organization_id, array['owner', 'admin']));
create policy organization_members_admin_update on enterprise.organization_members
    for update to authenticated
    using (identity.has_org_role(organization_id, array['owner', 'admin']))
    with check (identity.has_org_role(organization_id, array['owner', 'admin']));
create policy organization_members_owner_delete on enterprise.organization_members
    for delete to authenticated
    using (identity.has_org_role(organization_id, array['owner']));

create policy organization_invites_admin_all on enterprise.organization_invites
    for select to authenticated
    using (identity.has_org_role(organization_id, array['owner', 'admin']));
create policy organization_invites_admin_insert on enterprise.organization_invites
    for insert to authenticated
    with check (identity.has_org_role(organization_id, array['owner', 'admin']));
create policy organization_invites_admin_update on enterprise.organization_invites
    for update to authenticated
    using (identity.has_org_role(organization_id, array['owner', 'admin']))
    with check (identity.has_org_role(organization_id, array['owner', 'admin']));

create policy enterprise_settings_member_read on enterprise.enterprise_settings
    for select to authenticated
    using (identity.is_active_org_member(organization_id));
create policy enterprise_settings_admin_write on enterprise.enterprise_settings
    for insert to authenticated
    with check (identity.has_org_role(organization_id, array['owner', 'admin']));
create policy enterprise_settings_admin_update on enterprise.enterprise_settings
    for update to authenticated
    using (identity.has_org_role(organization_id, array['owner', 'admin']))
    with check (identity.has_org_role(organization_id, array['owner', 'admin']));

-- Row grants (row access is filtered by the policies above).
grant select, insert, update on enterprise.organizations to authenticated;
grant select, insert, update on enterprise.internal_incidents to authenticated;
grant select, insert, update, delete on enterprise.organization_members to authenticated;
grant select, insert, update on enterprise.organization_invites to authenticated;
grant select, insert, update on enterprise.enterprise_settings to authenticated;
