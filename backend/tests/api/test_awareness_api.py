"""API tests: awareness quizzes, server-side grading, idempotent token awards."""

import uuid

import psycopg2


def _setup_quiz(api_client):
    """Create a published article + quiz with 5 questions (3 options each, one
    correct) directly in the DB; return (article_slug, quiz_id, {question_id: correct_option_id})."""
    conn = psycopg2.connect("host=localhost port=54329 dbname=vsuraksha_api_test user=postgres")
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            """
            insert into awareness.articles (id, title, slug, content, category, status, published_at)
            values (%s, 'Quiz API test article', %s, '# Content', 'phishing', 'published', now())
            on conflict (slug) do update set status = 'published'
            returning id
            """,
            (uuid.uuid4(), f"quiz-api-test-{uuid.uuid4().hex[:8]}"),
        )
        article_id = cur.fetchone()[0]
        quiz_id = uuid.uuid4()
        cur.execute(
            "insert into awareness.quizzes (id, article_id, title, question_count,"
            " pass_percentage, status) values (%s, %s, 'Quiz API test', 5, 80.00, 'published')"
            " returning id",
            (quiz_id, article_id),
        )
        answers = {}
        for q_index in range(5):
            question_id = uuid.uuid4()
            cur.execute(
                "insert into awareness.questions (id, quiz_id, question_text, status)"
                " values (%s, %s, %s, 'active')",
                (question_id, quiz_id, f"Question {q_index} text?"),
            )
            correct_option = uuid.uuid4()
            answers[str(question_id)] = str(correct_option)
            for o_index in range(3):
                cur.execute(
                    "insert into awareness.question_options (id, question_id, option_text, is_correct)"
                    " values (%s, %s, %s, %s)",
                    (correct_option if o_index == 0 else uuid.uuid4(),
                     question_id, f"Option {o_index}", o_index == 0),
                )
    conn.close()
    return quiz_id, answers


def _token_balance(api_client, headers) -> int:
    response = api_client.get("/api/v1/awareness/me/tokens", headers=headers)
    assert response.status_code == 200
    return response.json()["data"]["balance"]


def _quiz_payload(api_client, quiz_id, answers, correct_count, headers):
    """Build an answers payload with exactly correct_count correct answers."""
    fetched = api_client.get(
        f"/api/v1/awareness/quizzes/{quiz_id}", headers=headers
    ).json()["data"]
    chosen = []
    for q in fetched["questions"]:
        qid = q["id"]
        if sum(1 for c in chosen if c["correct"]) >= correct_count:
            # pick a wrong option
            wrong = next(o for o in q["options"] if o["id"] != answers[qid])
            chosen.append({"question_id": qid, "option_id": wrong["id"], "correct": False})
        else:
            chosen.append({"question_id": qid, "option_id": answers[qid], "correct": True})
    return {
        "answers": [
            {"question_id": c["question_id"], "option_id": c["option_id"]} for c in chosen
        ]
    }


class TestAwarenessFlow:
    def test_quiz_has_no_answer_key(self, api_client, alice_headers):
        quiz_id, answers = _setup_quiz(api_client)
        response = api_client.get(f"/api/v1/awareness/quizzes/{quiz_id}", headers=alice_headers)
        assert response.status_code == 200
        body = response.json()["data"]
        assert len(body["questions"]) == 5
        for q in body["questions"]:
            assert "is_correct" not in q
            for option in q["options"]:
                assert "is_correct" not in option
                assert "correct" not in option

    def test_pass_awards_tokens_once(self, api_client, alice_headers):
        quiz_id, answers = _setup_quiz(api_client)
        balance_before = _token_balance(api_client, alice_headers)
        start = api_client.post(f"/api/v1/awareness/quizzes/{quiz_id}/attempts", headers=alice_headers)
        assert start.status_code == 201
        attempt_id = start.json()["data"]["attempt_id"]

        payload = _quiz_payload(api_client, quiz_id, answers, 4, alice_headers)
        submit = api_client.post(
            f"/api/v1/awareness/attempts/{attempt_id}/submit", json=payload, headers=alice_headers
        )
        assert submit.status_code == 200
        data = submit.json()["data"]
        assert data["passed"] is True
        assert data["correct_count"] == 4
        assert data["tokens_awarded"] == 10

        assert _token_balance(api_client, alice_headers) == balance_before + 10

    def test_fail_below_threshold(self, api_client, alice_headers):
        quiz_id, answers = _setup_quiz(api_client)
        balance_before = _token_balance(api_client, alice_headers)
        attempt = api_client.post(
            f"/api/v1/awareness/quizzes/{quiz_id}/attempts", headers=alice_headers
        ).json()["data"]["attempt_id"]
        payload = _quiz_payload(api_client, quiz_id, answers, 3, alice_headers)
        submit = api_client.post(
            f"/api/v1/awareness/attempts/{attempt}/submit", json=payload, headers=alice_headers
        )
        assert submit.status_code == 200
        data = submit.json()["data"]
        assert data["passed"] is False
        assert data["tokens_awarded"] == 0
        assert _token_balance(api_client, alice_headers) == balance_before

    def test_duplicate_submission_rejected(self, api_client, alice_headers):
        quiz_id, answers = _setup_quiz(api_client)
        balance_before = _token_balance(api_client, alice_headers)
        attempt = api_client.post(
            f"/api/v1/awareness/quizzes/{quiz_id}/attempts", headers=alice_headers
        ).json()["data"]["attempt_id"]
        payload = _quiz_payload(api_client, quiz_id, answers, 5, alice_headers)
        first = api_client.post(
            f"/api/v1/awareness/attempts/{attempt}/submit", json=payload, headers=alice_headers
        )
        assert first.status_code == 200
        second = api_client.post(
            f"/api/v1/awareness/attempts/{attempt}/submit", json=payload, headers=alice_headers
        )
        assert second.status_code == 409
        assert second.json()["error"]["code"] == "DUPLICATE_REQUEST"
        # Tokens were awarded exactly once.
        assert _token_balance(api_client, alice_headers) == balance_before + 10

    def test_cannot_submit_others_attempt(self, api_client, alice_headers, bob_headers):
        quiz_id, answers = _setup_quiz(api_client)
        attempt = api_client.post(
            f"/api/v1/awareness/quizzes/{quiz_id}/attempts", headers=alice_headers
        ).json()["data"]["attempt_id"]
        payload = _quiz_payload(api_client, quiz_id, answers, 5, alice_headers)
        response = api_client.post(
            f"/api/v1/awareness/attempts/{attempt}/submit", json=payload, headers=bob_headers
        )
        assert response.status_code == 403

    def test_invalid_option_rejected(self, api_client, alice_headers):
        quiz_id, answers = _setup_quiz(api_client)
        attempt = api_client.post(
            f"/api/v1/awareness/quizzes/{quiz_id}/attempts", headers=alice_headers
        ).json()["data"]["attempt_id"]
        fetched = api_client.get(f"/api/v1/awareness/quizzes/{quiz_id}", headers=alice_headers).json()["data"]
        q0 = fetched["questions"][0]
        other_q = fetched["questions"][1]
        # Option from another question — composite FK + API validation block it.
        payload = {"answers": [{"question_id": q0["id"], "option_id": other_q["options"][0]["id"]}]}
        response = api_client.post(
            f"/api/v1/awareness/attempts/{attempt}/submit", json=payload, headers=alice_headers
        )
        assert response.status_code == 422



