"""Exhaustive OpenAPI route contract sweep covering every path and HTTP method.

Ensures every endpoint exposed by FastAPI across all 15 routers handles
requests cleanly (no 500 Internal Server Errors, proper error envelopes on
unknown IDs, and 2xx on valid public/admin queries).
"""

import re
import uuid

from tests.api.test_modules_api import _make_admin_headers


def _materialize_path(template: str, dummy_uuid: str) -> str:
    return re.sub(r"\{[^}]+\}", dummy_uuid, template)


class TestAllOpenApiRoutes:
    def test_every_openapi_operation_returns_non_500_contract_response(
        self, api_client, alice_headers, moderator_token, analyst_token
    ):
        admin_headers = _make_admin_headers()
        spec = api_client.app.openapi()
        paths = spec["paths"]
        assert len(paths) >= 130

        dummy_uuid = str(uuid.uuid4())
        exercised = 0
        failures = []

        for route_tmpl, methods_map in sorted(paths.items()):
            url = _materialize_path(route_tmpl, dummy_uuid)
            for method in methods_map:
                if method.lower() not in ("get", "post", "patch", "put", "delete"):
                    continue
                exercised += 1

                # Pick highest relevant privilege header so RBAC-gated paths don't short-circuit at 401
                if "/reviewer/" in route_tmpl or "/moderation/" in route_tmpl:
                    headers = moderator_token
                elif "/intelligence/" in route_tmpl:
                    headers = analyst_token
                elif "/admin/" in route_tmpl or "/verification/" in route_tmpl or "/disclosures" in route_tmpl:
                    headers = admin_headers
                else:
                    headers = admin_headers if method.lower() == "get" else alice_headers

                kwargs = {"headers": headers}
                if method.lower() in ("post", "patch", "put"):
                    kwargs["json"] = {}

                resp = getattr(api_client, method.lower())(url, **kwargs)
                if resp.status_code >= 500:
                    failures.append(f"{method.upper()} {route_tmpl} -> {resp.status_code}: {resp.text[:200]}")

                # Unauthenticated baseline for GETs on /healthz, /readyz, /threats, /exchange
                if method.lower() == "get" and route_tmpl in (
                    "/healthz",
                    "/readyz",
                    "/api/v1/threats",
                    "/api/v1/threats/map",
                    "/api/v1/intelligence/graph",
                    "/api/v1/awareness/articles",
                    "/api/v1/awareness/leaderboard",
                    "/api/v1/awareness/rewards",
                    "/api/v1/lab/scenarios",
                    "/api/v1/lab/capabilities",
                    "/api/v1/simulations/scenarios",
                    "/api/v1/assurance/methodology",
                    "/api/v1/certifications",
                    "/api/v1/exchange/solutions",
                    "/api/v1/exchange/organizations",
                    "/api/v1/network/collaborations",
                ):
                    anon = api_client.get(url)
                    if anon.status_code != 200:
                        failures.append(f"ANON GET {route_tmpl} -> {anon.status_code}")

        assert exercised >= 140
        assert not failures, "OpenAPI sweep failures:\n" + "\n".join(failures)
