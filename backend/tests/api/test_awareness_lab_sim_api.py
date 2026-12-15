"""Integration tests for complete Awareness, Cyber Lab & Simulation backends."""

import uuid

import psycopg2

from tests.api.conftest import API_TEST_DSN, make_token


def _make_admin_headers():
    admin_id = uuid.UUID("55555555-5555-4555-8555-555555555555")
    conn = psycopg2.connect(API_TEST_DSN)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "insert into auth.users (id, email) values (%s, 'admin@example.test') on conflict (id) do nothing",
            (admin_id,),
        )
        cur.execute(
            "insert into identity.profiles (id, display_name, username) values (%s, 'Platform Admin', 'platformadmin') on conflict (id) do nothing",
            (admin_id,),
        )
        cur.execute(
            "insert into identity.user_roles (user_id, role_id) select %s, id from identity.roles where role_key = 'platform_admin' on conflict do nothing",
            (admin_id,),
        )
    conn.close()
    return {"Authorization": f"Bearer {make_token(admin_id)}"}


class TestAwarenessComplete:
    def test_quiz_pass_updates_streak_badges_leaderboard_and_reward_claim(self, api_client, alice_headers):
        # 1. Create a second quiz or pass existing seeded quiz twice to hit 20 tokens for reward claim
        admin_headers = _make_admin_headers()
        articles = api_client.get("/api/v1/awareness/articles").json()["data"]
        assert len(articles) >= 1
        article_id = articles[0]["id"]

        # Create a 5-question quiz (4/5 = 80% pass threshold)
        q_res = api_client.post(
            "/api/v1/awareness/quizzes",
            json={
                "article_id": article_id,
                "title": "UPI Safety Deep Check",
                "pass_percentage": 80.0,
                "questions": [
                    {
                        "question_text": f"Question {i}: Never enter PIN to receive money?",
                        "explanation": "PIN is only for sending money.",
                        "difficulty": "easy",
                        "options": [
                            {"option_text": "True", "is_correct": True},
                            {"option_text": "False", "is_correct": False},
                        ],
                    }
                    for i in range(1, 6)
                ],
            },
            headers=admin_headers,
        )
        assert q_res.status_code == 201
        quiz_id = q_res.json()["data"]["id"]

        # Start and pass attempt cleanly (discover option texts cleanly without answer key in GET)
        quiz_view = api_client.get(f"/api/v1/awareness/quizzes/{quiz_id}", headers=alice_headers)
        assert quiz_view.status_code == 200
        questions = quiz_view.json()["data"]["questions"]
        assert all("is_correct" not in opt for q in questions for opt in q["options"])

        # Pass two quizzes so Alice gets >= 20 tokens (seeded cyber_defender_certificate costs 20 tokens)
        for _ in range(2):
            att = api_client.post(f"/api/v1/awareness/quizzes/{quiz_id}/attempts", headers=alice_headers)
            assert att.status_code == 201
            attempt_id = att.json()["data"]["attempt_id"]
            answers = []
            for q in questions:
                true_opt = next(o for o in q["options"] if o["option_text"] == "True")
                answers.append({"question_id": q["id"], "option_id": true_opt["id"]})
            sub = api_client.post(
                f"/api/v1/awareness/attempts/{attempt_id}/submit",
                json={"answers": answers},
                headers=alice_headers,
            )
            assert sub.status_code == 200
            assert sub.json()["data"]["passed"] is True
            assert sub.json()["data"]["tokens_awarded"] == 10

        # Check streak, badge, and leaderboard
        progress = api_client.get("/api/v1/awareness/me/progress", headers=alice_headers)
        assert progress.status_code == 200
        pdata = progress.json()["data"]
        assert pdata["streak"]["current_streak"] >= 1
        assert pdata["streak"]["total_passed_quizzes"] >= 2
        assert any(b["name"] == "first_quiz" for b in pdata["badges_earned"])

        lb = api_client.get("/api/v1/awareness/leaderboard?limit=100")
        assert lb.status_code == 200
        assert len(lb.json()["data"]["entries"]) >= 1

        # Claim 20-token reward & check idempotent replay
        rewards = api_client.get("/api/v1/awareness/rewards").json()["data"]
        cert_reward = next(r for r in rewards if r["name"] == "cyber_defender_certificate")
        claim_headers = {**alice_headers, "Idempotency-Key": "claim-alice-cert-001"}
        claim = api_client.post(f"/api/v1/awareness/rewards/{cert_reward['id']}/claim", headers=claim_headers)
        assert claim.status_code == 200
        claim_id = claim.json()["data"]["claim_id"]

        replay = api_client.post(f"/api/v1/awareness/rewards/{cert_reward['id']}/claim", headers=claim_headers)
        assert replay.status_code == 200
        assert replay.json()["data"]["claim_id"] == claim_id


class TestCyberLabAndSimulation:
    def test_lab_exercise_snapshot_reset_replay_and_tenant_isolation(
        self, api_client, alice_headers, bob_headers
    ):
        scenarios = api_client.get("/api/v1/lab/scenarios")
        assert scenarios.status_code == 200
        sc_id = scenarios.json()["data"][0]["id"]

        # Start isolated lab run as Alice
        run_res = api_client.post("/api/v1/lab/runs", json={"scenario_id": sc_id}, headers=alice_headers)
        assert run_res.status_code == 201
        run_id = run_res.json()["data"]["id"]

        # Bob cannot access or mutate Alice's isolated run
        bob_read = api_client.get(f"/api/v1/lab/runs/{run_id}", headers=bob_headers)
        assert bob_read.status_code == 403

        # Inspect nodes and perform guided exercise actions
        detail = api_client.get(f"/api/v1/lab/runs/{run_id}", headers=alice_headers).json()["data"]
        risky_nodes = [n for n in detail["nodes"] if n["risk_level"] in ("high", "critical", "medium")]
        assert len(risky_nodes) >= 1

        # Create snapshot before blocking
        snap = api_client.post(f"/api/v1/lab/runs/{run_id}/snapshots", headers=alice_headers)
        assert snap.status_code == 201
        snap_id = snap.json()["data"]["snapshot"]["id"]

        # Act on all risky nodes to achieve high containment score
        for node in risky_nodes:
            act = api_client.post(
                f"/api/v1/lab/runs/{run_id}/actions",
                json={"action_name": "block", "target_node_key": node["node_key"]},
                headers=alice_headers,
            )
            assert act.status_code == 200

        comp = api_client.post(f"/api/v1/lab/runs/{run_id}/complete", headers=alice_headers)
        assert comp.status_code == 200
        assert comp.json()["data"]["result"]["containment_score"] == 100.0
        assert comp.json()["data"]["tokens_awarded"] == 15

        # Reset back to snapshot and verify replay timeline preserves full ordered history
        reset = api_client.post(
            f"/api/v1/lab/runs/{run_id}/reset",
            json={"snapshot_id": snap_id},
            headers=alice_headers,
        )
        assert reset.status_code == 200
        assert reset.json()["data"]["run"]["run_status"] == "running"

        replay = api_client.get(f"/api/v1/simulations/runs/{run_id}/replay", headers=alice_headers)
        assert replay.status_code == 200
        timeline = replay.json()["data"]["timeline"]
        seqs = [e["sequence_number"] for e in timeline]
        assert seqs == sorted(seqs)
        assert any(e["event_type"] == "run.reset" for e in timeline)

        # Pause/Resume commands via simulation API
        pause = api_client.post(
            f"/api/v1/simulations/runs/{run_id}/commands",
            json={"command_type": "pause", "reason": "Instructor pause"},
            headers=alice_headers,
        )
        assert pause.status_code == 200
        assert pause.json()["data"]["run_status"] == "paused"
