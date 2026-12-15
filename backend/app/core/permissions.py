"""Actor context and authorization (VS-SEC-005 §6, DOC-14 §5).

Identity is authenticated via JWT; authorization is loaded from trusted database
records (global roles + organization memberships) — never from token claims or
request bodies. Permission keys follow VS-SEC-005 §6.3.
"""

import uuid
from dataclasses import dataclass, field

from app.core.database import fetch_all, fetch_one
from app.core.errors import AppError, ErrorCodes


@dataclass(frozen=True)
class OrganizationMembership:
    organization_id: uuid.UUID
    membership_role: str
    membership_status: str


@dataclass(frozen=True)
class Actor:
    user_id: uuid.UUID
    account_status: str
    global_roles: frozenset[str] = field(default_factory=frozenset)
    permissions: frozenset[str] = field(default_factory=frozenset)
    memberships: tuple[OrganizationMembership, ...] = field(default=tuple)

    def has_role(self, *role_keys: str) -> bool:
        return bool(self.global_roles & set(role_keys))

    def has_permission(self, *permission_keys: str) -> bool:
        return bool(self.permissions & set(permission_keys))

    def has_perm(self, *permission_keys: str) -> bool:
        return self.has_permission(*permission_keys)

    def has_org_role(self, organization_id: uuid.UUID, roles: set[str] | frozenset[str]) -> bool:
        m = self.membership(organization_id)
        return m is not None and m.membership_status == "active" and m.membership_role in roles

    def membership(self, organization_id: uuid.UUID) -> OrganizationMembership | None:
        for m in self.memberships:
            if m.organization_id == organization_id:
                return m
        return None

    def active_membership(self, organization_id: uuid.UUID) -> OrganizationMembership:
        m = self.membership(organization_id)
        if m is None or m.membership_status != "active":
            raise AppError(
                code=ErrorCodes.TENANT_ACCESS_DENIED,
                message="Not a member of this organization.",
                status_code=403,
            )
        return m


ORG_ROLES_MANAGE = {"owner", "admin"}
ORG_ROLES_WRITE = {"owner", "admin", "analyst"}


def load_actor(conn, subject: str) -> Actor:
    """Load authoritative account status, roles, permissions and memberships."""
    if not _is_uuid(subject):
        raise AppError(
            code=ErrorCodes.INVALID_TOKEN, message="Invalid token.", status_code=401
        )
    user_id = uuid.UUID(subject)

    profile = fetch_one(
        conn,
        "select account_status from identity.profiles where id = %s",
        (user_id,),
    )
    if profile is None:
        raise AppError(
            code=ErrorCodes.AUTHENTICATION_REQUIRED,
            message="Profile not provisioned.",
            status_code=401,
        )
    if profile["account_status"] != "active":
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Account is not active.",
            status_code=403,
        )

    roles = {
        r["role_key"]
        for r in fetch_all(
            conn,
            """
            select r.role_key
            from identity.user_roles ur
            join identity.roles r on r.id = ur.role_id
            where ur.user_id = %s
              and ur.revoked_at is null
              and (ur.expires_at is null or ur.expires_at > now())
            """,
            (user_id,),
        )
    }

    permissions = {
        p["permission_key"]
        for p in fetch_all(
            conn,
            """
            select distinct p.permission_key
            from identity.user_roles ur
            join identity.roles r on r.id = ur.role_id
            join identity.role_permissions rp on rp.role_id = r.id
            join identity.permissions p on p.id = rp.permission_id
            where ur.user_id = %s
              and ur.revoked_at is null
              and (ur.expires_at is null or ur.expires_at > now())
            """,
            (user_id,),
        )
    }

    memberships = tuple(
        OrganizationMembership(
            organization_id=m["organization_id"],
            membership_role=m["membership_role"],
            membership_status=m["membership_status"],
        )
        for m in fetch_all(
            conn,
            """
            select organization_id, membership_role, membership_status
            from enterprise.organization_members
            where user_id = %s
            """,
            (user_id,),
        )
    )

    return Actor(
        user_id=user_id,
        account_status=profile["account_status"],
        global_roles=frozenset(roles),
        permissions=frozenset(permissions),
        memberships=memberships,
    )


def require(actor: Actor, *permission_keys: str) -> None:
    if not actor.has_permission(*permission_keys):
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="You do not have permission to perform this action.",
            status_code=403,
        )


def require_org_role(actor: Actor, organization_id: uuid.UUID, roles: set[str]) -> None:
    membership = actor.active_membership(organization_id)
    if membership.membership_role not in roles:
        raise AppError(
            code=ErrorCodes.PERMISSION_DENIED,
            message="Your organization role does not permit this action.",
            status_code=403,
        )


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except (ValueError, AttributeError, TypeError):
        return False
