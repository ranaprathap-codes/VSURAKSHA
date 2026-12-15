"""Awareness routes: articles, quizzes, attempts, tokens (api-contract §9.7).

Server-authoritative grading: the answer key never leaves the database
(question_options has no client grant). Token awards are idempotent via the
ledger's unique idempotency key (`quiz:<attempt_id>`), written in the SAME
transaction as the attempt evaluation (WF-006 §10.5).
"""

import hashlib
import json
import re
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, Query, Request
from pydantic import BaseModel, Field

from app.api.dependencies import get_actor, get_request_id
from app.api.v1.schemas import QuizSubmission
from app.core.config import settings
from app.core.database import fetch_all, fetch_one, service_context, user_context
from app.core.errors import AppError, ErrorCodes
from app.core.permissions import Actor, require
from app.core.rate_limit import check_rate
from app.services.audit import idempotency_complete, idempotency_probe, idempotency_reserve, write_audit

router = APIRouter(prefix="/awareness", tags=["awareness"])


@router.get("/articles")
def list_articles(request: Request):
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select id, slug, title, summary, category, published_at
            from awareness.articles
            where status in ('published', 'updated')
            order by published_at desc
            limit 50
            """,
        )
    return {"data": [
        {
            "id": str(r["id"]), "slug": r["slug"], "title": r["title"],
            "summary": r["summary"], "category": r["category"],
            "published_at": r["published_at"].isoformat() if r["published_at"] else None,
        }
        for r in rows
    ]}


@router.get("/articles/{slug}")
def get_article(slug: str, request: Request):
    with service_context() as conn:
        article = fetch_one(
            conn,
            "select id, slug, title, summary, content, category, published_at"
            " from awareness.articles where slug = %s and status in ('published','updated')",
            (slug,),
        )
        if article is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Article not found.", status_code=404)
        quizzes = fetch_all(
            conn,
            "select id, title, question_count, pass_percentage from awareness.quizzes"
            " where article_id = %s and status = 'published'",
            (article["id"],),
        )
    return {
        "data": {
            "id": str(article["id"]), "slug": article["slug"],
            "title": article["title"], "summary": article["summary"],
            "content": article["content"], "category": article["category"],
            "published_at": article["published_at"].isoformat() if article["published_at"] else None,
            "quizzes": [
                {"id": str(q["id"]), "title": q["title"],
                 "question_count": q["question_count"],
                 "pass_percentage": float(q["pass_percentage"])}
                for q in quizzes
            ],
        }
    }


@router.get("/quizzes")
def list_quizzes(request: Request):
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select q.id, q.article_id, q.title, q.question_count, q.pass_percentage,
                   a.slug as article_slug, a.title as article_title, a.category
            from awareness.quizzes q
            join awareness.articles a on a.id = q.article_id
            where q.status = 'published' and a.status in ('published', 'updated')
            order by q.created_at desc
            limit 50
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "article_id": str(r["article_id"]),
                "article_slug": r["article_slug"],
                "article_title": r["article_title"],
                "category": r["category"],
                "title": r["title"],
                "question_count": r["question_count"],
                "pass_percentage": float(r["pass_percentage"]),
            }
            for r in rows
        ]
    }


@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: str, request: Request, actor: Actor = Depends(get_actor)):
    """Fetch a quiz WITHOUT the answer key (api-contract §9.7)."""
    with service_context() as conn:
        quiz = fetch_one(
            conn,
            """
            select q.id, q.title, q.question_count, q.pass_percentage
            from awareness.quizzes q
            join awareness.articles a on a.id = q.article_id
            where q.id = %s and q.status = 'published'
              and a.status in ('published', 'updated')
            """,
            (quiz_id,),
        )
        if quiz is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Quiz not found.", status_code=404)
        questions = fetch_all(
            conn,
            """
            select id, question_text, difficulty
            from awareness.questions
            where quiz_id = %s and status = 'active'
            order by id
            """,
            (quiz_id,),
        )
        # Options are returned WITHOUT is_correct.
        options_by_question: dict = {}
        if questions:
            option_rows = fetch_all(
                conn,
                """
                select id, question_id, option_text
                from awareness.question_options
                where question_id = any(%s)
                order by id
                """,
                ([q["id"] for q in questions],),
            )
            for o in option_rows:
                options_by_question.setdefault(str(o["question_id"]), []).append(
                    {"id": str(o["id"]), "option_text": o["option_text"]}
                )
    return {
        "data": {
            "quiz_id": str(quiz["id"]),
            "title": quiz["title"],
            "question_count": quiz["question_count"],
            "pass_percentage": float(quiz["pass_percentage"]),
            "questions": [
                {
                    "id": str(q["id"]),
                    "question_text": q["question_text"],
                    "difficulty": q["difficulty"],
                    "options": options_by_question.get(str(q["id"]), []),
                }
                for q in questions
            ],
        }
    }


@router.post("/quizzes/{quiz_id}/attempts", status_code=201)
def start_attempt(quiz_id: str, request: Request, actor: Actor = Depends(get_actor)):
    with user_context({"sub": str(actor.user_id)}) as conn:
        cur = conn.cursor()
        quiz = fetch_one(
            cur,
            "select id, question_count, status from awareness.quizzes where id = %s and status='published'",
            (quiz_id,),
        )
        if quiz is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Quiz not found.", status_code=404)
        attempt_number = _next_attempt_number(cur, quiz_id, str(actor.user_id))
        attempt_id = uuid.uuid4()
        cur.execute(
            """
            insert into awareness.quiz_attempts
                (id, quiz_id, user_id, attempt_number, status, question_order)
            values (%s, %s, %s, %s, 'in_progress', %s)
            returning id
            """,
            (attempt_id, quiz_id, actor.user_id, attempt_number,
             json.dumps([])),
        )
    return {"data": {"attempt_id": str(attempt_id), "attempt_number": attempt_number}}


def _next_attempt_number(cur, quiz_id, user_id) -> int:
    row = fetch_one(
        cur,
        "select coalesce(max(attempt_number), 0) + 1 as next from awareness.quiz_attempts"
        " where quiz_id = %s and user_id = %s",
        (quiz_id, user_id),
    )
    return row["next"]


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(
    attempt_id: str,
    payload: QuizSubmission,
    request: Request,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    if not check_rate("quiz", str(actor.user_id), settings.rate_limit_quiz_per_minute):
        raise AppError(code=ErrorCodes.RATE_LIMIT_EXCEEDED,
                       message="Too many quiz submissions.", status_code=429)

    # One transaction: evaluate + record + award tokens atomically (WF-006 §10.5).
    with service_context() as conn:
        cur = conn.cursor()
        attempt = fetch_one(
            cur,
            """
            select id, quiz_id, user_id, status, submitted_at
            from awareness.quiz_attempts where id = %s for update
            """,
            (attempt_id,),
        )
        if attempt is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND,
                           message="Attempt not found.", status_code=404)
        if attempt["user_id"] != actor.user_id:
            raise AppError(code=ErrorCodes.PERMISSION_DENIED,
                           message="Not your attempt.", status_code=403)
        if attempt["submitted_at"] is not None:
            raise AppError(code="DUPLICATE_REQUEST",
                           message="Attempt already submitted.", status_code=409)

        quiz = fetch_one(
            cur,
            "select q.id, q.question_count, q.pass_percentage"
            " from awareness.quizzes q where q.id = %s",
            (attempt["quiz_id"],),
        )
        questions = fetch_all(
            cur,
            "select id from awareness.questions where quiz_id = %s and status = 'active'",
            (attempt["quiz_id"],),
        )
        question_ids = {str(q["id"]) for q in questions}

        # Validate the answer set: each question answered at most once, options must
        # belong to the referenced question (composite FK also enforces this).
        seen = set()
        for answer in payload.answers:
            qid = answer.get("question_id")
            oid = answer.get("option_id")
            if qid not in question_ids:
                raise AppError(code=ErrorCodes.VALIDATION_ERROR,
                               message="Answer references an unknown question.",
                               status_code=422)
            if qid in seen:
                raise AppError(code=ErrorCodes.VALIDATION_ERROR,
                               message="Duplicate answer for a question.", status_code=422)
            seen.add(qid)
            opt = fetch_one(
                cur,
                "select question_id, is_correct from awareness.question_options where id = %s",
                (oid,),
            )
            if opt is None or str(opt["question_id"]) != qid:
                raise AppError(code=ErrorCodes.VALIDATION_ERROR,
                               message="Answer references an invalid option.", status_code=422)
            cur.execute(
                """
                insert into awareness.quiz_attempt_answers
                    (attempt_id, question_id, selected_option_id, is_correct)
                values (%s, %s, %s, %s)
                """,
                (attempt_id, qid, oid, bool(opt["is_correct"])),
            )

        # Grade server-side from stored correctness.
        correct_rows = fetch_all(
            cur,
            "select count(*) as c from awareness.quiz_attempt_answers"
            " where attempt_id = %s and is_correct = true",
            (attempt_id,),
        )
        correct_count = correct_rows[0]["c"]
        total = quiz["question_count"]
        percentage = round(100.0 * correct_count / total, 2) if total else 0.0
        passed = correct_count >= max(
            1, int(round(total * float(quiz["pass_percentage"]) / 100.0))
        )

        status_value = "passed" if passed else "failed"
        cur.execute(
            """
            update awareness.quiz_attempts
            set submitted_at = now(), correct_count = %s, total_count = %s,
                percentage = %s, passed = %s, status = %s
            where id = %s
            """,
            (correct_count, total, percentage, passed, status_value, attempt_id),
        )

        tokens_awarded = 0
        if passed:
            idempotency_key = f"quiz:{attempt_id}"
            cur.execute(
                """
                insert into awareness.token_ledger
                    (user_id, entry_type, amount, source_type, source_id, idempotency_key)
                values (%s, 'earn', %s, 'quiz_attempt', %s, %s)
                on conflict (idempotency_key) do nothing
                returning id
                """,
                (actor.user_id, _quiz_token_amount(percentage), attempt_id, idempotency_key),
            )
            if cur.fetchone() is not None:
                tokens_awarded = _quiz_token_amount(percentage)
                write_audit(
                    cur, actor_id=actor.user_id, actor_type="user",
                    action="token.earned", resource_type="quiz_attempt",
                    resource_id=uuid.UUID(attempt_id), request_id=response_id,
                    metadata={"amount": tokens_awarded, "source": "quiz"},
                )

        streak_info = None
        badges_awarded: list[dict] = []
        if passed:
            streak_info, badges_awarded = _record_pass_progress(
                cur,
                user_id=actor.user_id,
                attempt_id=attempt_id,
                request_id=response_id,
            )

        write_audit(
            cur, actor_id=actor.user_id, actor_type="user",
            action="awareness.attempt_evaluated", resource_type="quiz_attempt",
            resource_id=uuid.UUID(attempt_id), request_id=response_id,
            metadata={"correct": correct_count, "total": total, "passed": passed},
        )

    return {
        "data": {
            "attempt_id": attempt_id,
            "correct_count": correct_count,
            "total_questions": total,
            "percentage": percentage,
            "passed": passed,
            "tokens_awarded": tokens_awarded,
            "streak": streak_info,
            "badges_awarded": badges_awarded,
        }
    }


def _quiz_token_amount(percentage: float) -> int:
    """Provisional token policy (PRD §9): 10 tokens per passed standard quiz."""
    return 10


def _ensure_open_weekly_period(cur) -> dict:
    period = fetch_one(
        cur,
        """
        select id, starts_at, ends_at
        from awareness.leaderboard_periods
        where period_type = 'weekly' and status = 'open'
          and now() >= starts_at and now() < ends_at
        order by starts_at desc
        limit 1
        """,
    )
    if period is not None:
        return period
    now = datetime.now(UTC)
    week_start = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    week_end = week_start + timedelta(days=7)
    cur.execute(
        """
        insert into awareness.leaderboard_periods
            (period_type, starts_at, ends_at, timezone, status)
        values ('weekly', %s, %s, 'UTC', 'open')
        returning id, starts_at, ends_at
        """,
        (week_start, week_end),
    )
    row = cur.fetchone()
    return {"id": row[0], "starts_at": row[1], "ends_at": row[2]}


def _record_pass_progress(cur, *, user_id, attempt_id: str, request_id: str) -> tuple[dict, list[dict]]:
    """Update streak, evaluate badges, and refresh weekly top-100 leaderboard."""
    today = datetime.now(UTC).date()
    existing = fetch_one(
        cur,
        """
        select user_id, current_streak, longest_streak, total_passed_quizzes, last_activity_date
        from awareness.learning_streaks
        where user_id = %s
        for update
        """,
        (user_id,),
    )
    if existing is None:
        cur_streak, longest, total_passed = 1, 1, 1
        cur.execute(
            """
            insert into awareness.learning_streaks
                (user_id, current_streak, longest_streak, total_passed_quizzes, last_activity_date)
            values (%s, 1, 1, 1, %s)
            """,
            (user_id, today),
        )
    else:
        total_passed = existing["total_passed_quizzes"] + 1
        last_date = existing["last_activity_date"]
        if last_date == today:
            cur_streak = existing["current_streak"]
        elif last_date == today - timedelta(days=1):
            cur_streak = existing["current_streak"] + 1
        else:
            cur_streak = 1
        longest = max(existing["longest_streak"], cur_streak)
        cur.execute(
            """
            update awareness.learning_streaks
            set current_streak = %s,
                longest_streak = %s,
                total_passed_quizzes = %s,
                last_activity_date = %s,
                updated_at = now()
            where user_id = %s
            """,
            (cur_streak, longest, total_passed, today, user_id),
        )

    # Evaluate active badge catalog against streak and total passed quizzes.
    badges = fetch_all(
        cur,
        "select id, name, badge_type, criteria from awareness.badges where status = 'active'",
    )
    newly_awarded: list[dict] = []
    for badge in badges:
        crit = badge["criteria"] or {}
        req_passed = crit.get("passed_quizzes")
        req_streak = crit.get("streak_days")
        qualifies = False
        if req_passed is not None and total_passed >= int(req_passed):
            qualifies = True
        if req_streak is not None and cur_streak >= int(req_streak):
            qualifies = True
        if not qualifies:
            continue
        cur.execute(
            """
            insert into awareness.user_badges (user_id, badge_id, source_reference)
            values (%s, %s, %s)
            on conflict (user_id, badge_id) do nothing
            returning earned_at
            """,
            (user_id, badge["id"], f"attempt:{attempt_id}"),
        )
        inserted = cur.fetchone()
        if inserted is not None:
            newly_awarded.append({"id": str(badge["id"]), "name": badge["name"], "badge_type": badge["badge_type"]})
            write_audit(
                cur,
                actor_id=user_id,
                actor_type="user",
                action="awareness.badge_earned",
                resource_type="badge",
                resource_id=badge["id"],
                request_id=request_id,
                metadata={"badge_name": badge["name"], "attempt_id": attempt_id},
            )

    # Refresh open weekly leaderboard score and ranks.
    period = _ensure_open_weekly_period(cur)
    earned_row = fetch_one(
        cur,
        """
        select coalesce(sum(amount), 0) as score
        from awareness.token_ledger
        where user_id = %s and entry_type = 'earn'
          and created_at >= %s and created_at < %s
        """,
        (user_id, period["starts_at"], period["ends_at"]),
    )
    user_score = int(earned_row["score"]) if earned_row else 0
    cur.execute(
        """
        insert into awareness.leaderboard_entries (period_id, user_id, score, rank, calculated_at)
        values (%s, %s, %s, 1, now())
        on conflict (period_id, user_id) do update
          set score = excluded.score,
              calculated_at = now()
        """,
        (period["id"], user_id, user_score),
    )
    cur.execute(
        """
        with ranked as (
            select id, row_number() over (order by score desc, calculated_at asc, id asc) as new_rank
            from awareness.leaderboard_entries
            where period_id = %s
        )
        update awareness.leaderboard_entries e
        set rank = ranked.new_rank
        from ranked
        where e.id = ranked.id
        """,
        (period["id"],),
    )

    return (
        {
            "current_streak": cur_streak,
            "longest_streak": longest,
            "total_passed_quizzes": total_passed,
            "last_activity_date": today.isoformat(),
        },
        newly_awarded,
    )


@router.get("/me/tokens")
def my_tokens(request: Request, actor: Actor = Depends(get_actor)):
    with user_context({"sub": str(actor.user_id)}) as conn:
        rows = fetch_all(
            conn,
            """
            select entry_type, amount, source_type, created_at, idempotency_key
            from awareness.token_ledger
            where user_id = %s
            order by created_at desc
            limit 100
            """,
            (actor.user_id,),
        )
    balance = sum(r["amount"] for r in rows) if rows else 0
    return {
        "data": {
            "balance": balance,
            "ledger": [
                {
                    "entry_type": r["entry_type"], "amount": r["amount"],
                    "source_type": r["source_type"],
                    "created_at": r["created_at"].isoformat(),
                }
                for r in rows
            ],
        }
    }


@router.get("/badges")
def list_badges(request: Request):
    with service_context() as conn:
        rows = fetch_all(
            conn,
            "select id, name, description, badge_type, criteria, status from awareness.badges where status = 'active' order by created_at asc",
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "name": r["name"],
                "description": r["description"],
                "badge_type": r["badge_type"],
                "criteria": r["criteria"],
            }
            for r in rows
        ]
    }


@router.get("/me/progress")
def my_awareness_progress(request: Request, actor: Actor = Depends(get_actor)):
    with user_context({"sub": str(actor.user_id)}) as conn:
        bal = fetch_one(
            conn,
            "select coalesce(sum(amount), 0) as balance from awareness.token_ledger where user_id = %s",
            (actor.user_id,),
        )
        streak = fetch_one(
            conn,
            "select current_streak, longest_streak, total_passed_quizzes, last_activity_date from awareness.learning_streaks where user_id = %s",
            (actor.user_id,),
        )
        badges = fetch_all(
            conn,
            """
            select b.id, b.name, b.description, b.badge_type, ub.earned_at, ub.source_reference
            from awareness.user_badges ub
            join awareness.badges b on b.id = ub.badge_id
            where ub.user_id = %s
            order by ub.earned_at desc
            """,
            (actor.user_id,),
        )
        attempts = fetch_all(
            conn,
            """
            select qa.id, qa.quiz_id, q.title as quiz_title, qa.correct_count, qa.total_count,
                   qa.percentage, qa.passed, qa.status, qa.submitted_at
            from awareness.quiz_attempts qa
            join awareness.quizzes q on q.id = qa.quiz_id
            where qa.user_id = %s
            order by qa.created_at desc
            limit 20
            """,
            (actor.user_id,),
        )
    return {
        "data": {
            "balance": int(bal["balance"]) if bal else 0,
            "streak": {
                "current_streak": streak["current_streak"] if streak else 0,
                "longest_streak": streak["longest_streak"] if streak else 0,
                "total_passed_quizzes": streak["total_passed_quizzes"] if streak else 0,
                "last_activity_date": streak["last_activity_date"].isoformat() if streak and streak["last_activity_date"] else None,
            },
            "badges_earned": [
                {
                    "id": str(b["id"]),
                    "name": b["name"],
                    "description": b["description"],
                    "badge_type": b["badge_type"],
                    "earned_at": b["earned_at"].isoformat(),
                }
                for b in badges
            ],
            "recent_attempts": [
                {
                    "attempt_id": str(a["id"]),
                    "quiz_id": str(a["quiz_id"]),
                    "quiz_title": a["quiz_title"],
                    "correct_count": a["correct_count"],
                    "total_count": a["total_count"],
                    "percentage": float(a["percentage"]) if a["percentage"] is not None else 0.0,
                    "passed": bool(a["passed"]),
                    "status": a["status"],
                    "submitted_at": a["submitted_at"].isoformat() if a["submitted_at"] else None,
                }
                for a in attempts
            ],
        }
    }


@router.get("/leaderboard")
def get_weekly_leaderboard(limit: int = Query(default=100, ge=1, le=100)):
    with service_context() as conn:
        period = fetch_one(
            conn,
            """
            select id, period_type, starts_at, ends_at, timezone, status
            from awareness.leaderboard_periods
            where period_type = 'weekly' and status = 'open'
            order by starts_at desc
            limit 1
            """,
        )
        if period is None:
            return {"data": {"period": None, "entries": []}}
        entries = fetch_all(
            conn,
            """
            select e.rank, e.score, e.user_id, p.username, p.display_name
            from awareness.leaderboard_entries e
            left join identity.profiles p on p.id = e.user_id
            where e.period_id = %s
            order by e.rank asc, e.score desc
            limit %s
            """,
            (period["id"], limit),
        )
    return {
        "data": {
            "period": {
                "id": str(period["id"]),
                "period_type": period["period_type"],
                "starts_at": period["starts_at"].isoformat(),
                "ends_at": period["ends_at"].isoformat(),
                "status": period["status"],
            },
            "entries": [
                {
                    "rank": r["rank"],
                    "score": r["score"],
                    "user_id": str(r["user_id"]),
                    "username": r["username"] or f"learner-{str(r['user_id'])[:6]}",
                    "display_name": r["display_name"] or "Learner",
                }
                for r in entries
            ],
        }
    }


@router.get("/rewards")
def list_rewards():
    with service_context() as conn:
        rows = fetch_all(
            conn,
            """
            select id, name, description, token_cost, stock_quantity, status
            from awareness.reward_catalog
            where status = 'active'
            order by token_cost asc, created_at asc
            """,
        )
    return {
        "data": [
            {
                "id": str(r["id"]),
                "name": r["name"],
                "description": r["description"],
                "token_cost": r["token_cost"],
                "stock_quantity": r["stock_quantity"],
                "status": r["status"],
            }
            for r in rows
        ]
    }


@router.post("/rewards/{reward_id}/claim")
def claim_reward(
    reward_id: str,
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    try:
        reward_uuid = uuid.UUID(reward_id)
    except ValueError as exc:
        raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Reward not found.", status_code=404) from exc

    idem = (idempotency_key or f"reward:{actor.user_id}:{reward_uuid}").strip()
    if len(idem) < 8:
        idem = f"rewardclaim-{idem}"
    idem = idem[:120]

    with service_context() as conn:
        cur = conn.cursor()
        existing_probe = idempotency_probe(
            cur, actor_id=actor.user_id, endpoint="POST:/awareness/rewards/claim", idempotency_key=idem
        )
        if existing_probe is not None and existing_probe["result_reference"]:
            claim = fetch_one(
                cur,
                "select id, reward_id, token_cost_snapshot, status, claimed_at from awareness.reward_claims where id = %s",
                (existing_probe["result_reference"],),
            )
            if claim:
                return {
                    "data": {
                        "claim_id": str(claim["id"]),
                        "reward_id": str(claim["reward_id"]),
                        "token_cost": claim["token_cost_snapshot"],
                        "status": claim["status"],
                        "claimed_at": claim["claimed_at"].isoformat(),
                    }
                }

        idempotency_reserve(
            cur,
            actor_id=actor.user_id,
            endpoint="POST:/awareness/rewards/claim",
            idempotency_key=idem,
            request_digest=hashlib.sha256(str(reward_uuid).encode()).hexdigest(),
        )

        reward = fetch_one(
            cur,
            "select id, name, token_cost, stock_quantity, status from awareness.reward_catalog where id = %s for update",
            (reward_uuid,),
        )
        if reward is None or reward["status"] != "active":
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Reward unavailable.", status_code=404)
        if reward["stock_quantity"] <= 0:
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Reward is out of stock.", status_code=409)

        bal_row = fetch_one(
            cur,
            "select coalesce(sum(amount), 0) as balance from awareness.token_ledger where user_id = %s",
            (actor.user_id,),
        )
        balance = int(bal_row["balance"]) if bal_row else 0
        cost = int(reward["token_cost"])
        if balance < cost:
            raise AppError(
                code=ErrorCodes.VALIDATION_ERROR,
                message=f"Insufficient tokens ({balance} available, {cost} required).",
                status_code=409,
            )

        cur.execute(
            """
            insert into awareness.reward_claims
                (user_id, reward_id, token_cost_snapshot, status, idempotency_key)
            values (%s, %s, %s, 'approved', %s)
            returning id, claimed_at
            """,
            (actor.user_id, reward_uuid, cost, idem),
        )
        claim_row = cur.fetchone()
        claim_id, claimed_at = claim_row[0], claim_row[1]

        if cost > 0:
            ledger_key = f"claim:{claim_id}"
            cur.execute(
                """
                insert into awareness.token_ledger
                    (user_id, entry_type, amount, source_type, source_id, idempotency_key, reason_code, created_by)
                values (%s, 'redeem', %s, 'reward_claim', %s, %s, 'REWARD_CLAIM', %s)
                """,
                (actor.user_id, -cost, claim_id, ledger_key, actor.user_id),
            )

        new_stock = reward["stock_quantity"] - 1
        cur.execute(
            "update awareness.reward_catalog set stock_quantity = %s, status = %s where id = %s",
            (new_stock, "exhausted" if new_stock == 0 else "active", reward_uuid),
        )
        cur.execute(
            "insert into awareness.reward_fulfillment (reward_claim_id, fulfillment_status) values (%s, 'pending')",
            (claim_id,),
        )
        idempotency_complete(
            cur,
            actor_id=actor.user_id,
            endpoint="POST:/awareness/rewards/claim",
            idempotency_key=idem,
            result_reference=str(claim_id),
        )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="awareness.reward_claimed",
            resource_type="reward_claim",
            resource_id=claim_id,
            request_id=response_id,
            metadata={"reward_id": str(reward_uuid), "token_cost": cost},
        )

    return {
        "data": {
            "claim_id": str(claim_id),
            "reward_id": str(reward_uuid),
            "reward_name": reward["name"],
            "token_cost": cost,
            "status": "approved",
            "claimed_at": claimed_at.isoformat(),
        }
    }


class ArticleCreateRequest(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    slug: str = Field(min_length=3, max_length=120)
    summary: str = Field(min_length=5, max_length=500)
    content: str = Field(min_length=20, max_length=40000)
    category: str = Field(min_length=2, max_length=60)
    publish: bool = True


class QuizOptionIn(BaseModel):
    option_text: str = Field(min_length=1, max_length=1000)
    is_correct: bool = False


class QuizQuestionIn(BaseModel):
    question_text: str = Field(min_length=5, max_length=2000)
    explanation: str = Field(default="", max_length=2000)
    difficulty: str = Field(default="medium")
    options: list[QuizOptionIn] = Field(min_length=2, max_length=6)


class QuizCreateRequest(BaseModel):
    article_id: str
    title: str = Field(min_length=3, max_length=200)
    pass_percentage: float = Field(default=80.0, ge=0.0, le=100.0)
    questions: list[QuizQuestionIn] = Field(min_length=1, max_length=20)


@router.post("/articles", status_code=201)
def create_article(
    payload: ArticleCreateRequest,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    require(actor, "awareness.content.manage")
    slug = re.sub(r"[^a-z0-9-]+", "-", payload.slug.lower()).strip("-")[:120]
    if len(slug) < 3:
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Slug must be at least 3 characters.", status_code=422)
    status_val = "published" if payload.publish else "draft"
    with service_context() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            insert into awareness.articles
                (title, slug, summary, content, category, status, author_id, published_at)
            values (%s, %s, %s, %s, %s, %s, %s, case when %s = 'published' then now() else null end)
            returning id, slug, status, published_at
            """,
            (
                payload.title.strip(),
                slug,
                payload.summary.strip(),
                payload.content.strip(),
                payload.category.strip(),
                status_val,
                actor.user_id,
                status_val,
            ),
        )
        row = cur.fetchone()
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="awareness.content_managed",
            resource_type="article",
            resource_id=row[0],
            request_id=response_id,
            metadata={"slug": row[1], "status": row[2]},
        )
    return {
        "data": {
            "id": str(row[0]),
            "slug": row[1],
            "status": row[2],
            "published_at": row[3].isoformat() if row[3] else None,
        }
    }


@router.post("/quizzes", status_code=201)
def create_quiz(
    payload: QuizCreateRequest,
    response_id: str = Depends(get_request_id),
    actor: Actor = Depends(get_actor),
):
    require(actor, "awareness.content.manage")
    try:
        article_uuid = uuid.UUID(payload.article_id)
    except ValueError as exc:
        raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid article_id.", status_code=422) from exc

    for q in payload.questions:
        if q.difficulty not in ("easy", "medium", "hard"):
            raise AppError(code=ErrorCodes.VALIDATION_ERROR, message="Invalid question difficulty.", status_code=422)
        if sum(1 for o in q.options if o.is_correct) != 1:
            raise AppError(
                code=ErrorCodes.VALIDATION_ERROR,
                message="Each quiz question must have exactly one correct option.",
                status_code=422,
            )

    with service_context() as conn:
        cur = conn.cursor()
        art = fetch_one(cur, "select id from awareness.articles where id = %s", (article_uuid,))
        if art is None:
            raise AppError(code=ErrorCodes.RESOURCE_NOT_FOUND, message="Article not found.", status_code=404)
        cur.execute(
            """
            insert into awareness.quizzes (article_id, title, question_count, pass_percentage, status)
            values (%s, %s, %s, %s, 'published')
            returning id
            """,
            (article_uuid, payload.title.strip(), len(payload.questions), payload.pass_percentage),
        )
        quiz_id = cur.fetchone()[0]
        for q in payload.questions:
            cur.execute(
                """
                insert into awareness.questions (quiz_id, question_text, explanation, difficulty, status)
                values (%s, %s, %s, %s, 'active')
                returning id
                """,
                (quiz_id, q.question_text.strip(), q.explanation.strip() or None, q.difficulty),
            )
            qid = cur.fetchone()[0]
            for opt in q.options:
                cur.execute(
                    """
                    insert into awareness.question_options (question_id, option_text, is_correct)
                    values (%s, %s, %s)
                    """,
                    (qid, opt.option_text.strip(), opt.is_correct),
                )
        write_audit(
            cur,
            actor_id=actor.user_id,
            actor_type="user",
            action="awareness.content_managed",
            resource_type="quiz",
            resource_id=quiz_id,
            request_id=response_id,
            metadata={"article_id": str(article_uuid), "question_count": len(payload.questions)},
        )
    return {
        "data": {
            "id": str(quiz_id),
            "article_id": str(article_uuid),
            "title": payload.title.strip(),
            "question_count": len(payload.questions),
            "pass_percentage": payload.pass_percentage,
            "status": "published",
        }
    }
