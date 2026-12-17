"""Shared AI Intelligence Pipeline (D-004 baseline + explainable hybrid analysis).

Capabilities:
- New and emerging scam identification + taxonomy classification.
- Exact (SHA-256), fuzzy (3-gram Jaccard), and semantic (TF-IDF cosine) duplicate matching.
- Suspicious and potentially false report analysis (signals only; never auto-rejects).
- Screenshot / evidence reuse detection via SHA-256 cross-report matching.
- URL, domain, IP, email, phone, UPI handle, wallet, and CVE entity extraction.
- Threat campaign & indicator correlation with suggested relationships.
- Separate severity, confidence, and review_priority scores with full provenance.

AI outputs NEVER independently verify, reject, publish, certify, or declare guilt.
"""

import hashlib
import json
import math
import re
import uuid
from collections import Counter

from app.core.database import fetch_all, fetch_one
from app.core.errors import AppError, ErrorCodes
from app.services.ai_gateway import enrich_with_hybrid_ai
from app.services.audit import write_audit, write_outbox

MODEL_NAME = "vsuraksha-hybrid-baseline"
MODEL_VERSION = "1.1.0"
PROMPT_VERSION = "deterministic-nlp-v1"

_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_DOMAIN_RE = re.compile(
    r"\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"(?:com|in|org|net|co\.in|xyz|info|io|online|shop|vip|biz|app)\b",
    re.IGNORECASE,
)
_IP_RE = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_UPI_RE = re.compile(
    r"\b[A-Za-z0-9._-]{3,}@(?:ok\w+|ybl|ibl|axl|paytm|upi|sbi|icici|hdfcbank|kotak)\b",
    re.IGNORECASE,
)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d[\d\s-]{8,14}\d)(?!\d)")
_EVM_WALLET_RE = re.compile(r"\b0x[0-9a-fA-F]{40}\b")
_CVE_RE = re.compile(r"\bCVE-\d{4}-\d{4,7}\b", re.IGNORECASE)

_CATEGORY_KEYWORDS = {
    "upi_payment_fraud": ("upi", "collect request", "gpay", "phonepe", "paytm", "qr code", "pin", "refund"),
    "phishing": ("phishing", "login link", "verify account", "kyc link", "spoofed", "credential"),
    "impersonation": ("impersonat", "pretend", "fake officer", "police", "trai", "customs", "ceo"),
    "fake_support": ("customer care", "helpline", "support call", "anydesk", "teamviewer", "callback"),
    "investment_fraud": ("guaranteed return", "crypto", "trading", "stock tip", "telegram group", "ponzi"),
    "identity_abuse": ("aadhaar", "pan card", "sim swap", "identity theft", "forged document"),
    "account_takeover": ("account takeover", "unauthorized login", "otp shared", "password changed", "hijack"),
    "malware": ("apk", "malware", "trojan", "ransomware", "payload", "spyware"),
    "data_exposure": ("data breach", "leaked", "exposed database", "dumped", "pii leak"),
    "social_engineering": ("urgency", "blackmail", "sextortion", "lottery", "prize", "threatened"),
    "vulnerability_disclosure": ("cve-", "xss", "sql injection", "rce", "ssrf", "vulnerability", "disclosure"),
}

_HIGH_SEVERITY_CATEGORIES = {
    "account_takeover", "data_exposure", "malware", "vulnerability_disclosure", "identity_abuse"
}


def _normalize_text(text: str) -> str:
    return " ".join((text or "").lower().split())


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]{2,}", _normalize_text(text))


def _char_ngrams(text: str, n: int = 3) -> set[str]:
    norm = _normalize_text(text)
    if len(norm) < n:
        return {norm} if norm else set()
    return {norm[i : i + n] for i in range(len(norm) - n + 1)}


def _jaccard_similarity(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return (len(a & b) / len(a | b)) * 100.0


def _tfidf_cosine(query_tokens: list[str], candidate_tokens: list[str], corpus_docs: list[list[str]]) -> float:
    if not query_tokens or not candidate_tokens:
        return 0.0
    n_docs = max(1, len(corpus_docs) + 1)
    df: Counter[str] = Counter()
    for doc in corpus_docs:
        for tok in set(doc):
            df[tok] += 1
    for tok in set(query_tokens):
        df[tok] += 1

    def vec(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        total = len(tokens)
        return {
            t: (cnt / total) * (math.log((1 + n_docs) / (1 + df[t])) + 1.0)
            for t, cnt in tf.items()
        }

    v1 = vec(query_tokens)
    v2 = vec(candidate_tokens)
    dot = sum(v1[t] * v2[t] for t in v1.keys() & v2.keys())
    mag1 = math.sqrt(sum(x * x for x in v1.values()))
    mag2 = math.sqrt(sum(x * x for x in v2.values()))
    if mag1 == 0.0 or mag2 == 0.0:
        return 0.0
    return round((dot / (mag1 * mag2)) * 100.0, 2)


def extract_indicators(text: str) -> list[dict]:
    """Extract and normalize threat observables from report text."""
    found: dict[tuple[str, str], str] = {}

    for m in _URL_RE.findall(text):
        norm = m.rstrip(".,);").lower()
        found[("url", norm)] = m.rstrip(".,);")
        host = norm.split("://", 1)[1].split("/", 1)[0].split(":")[0]
        if "." in host and not _IP_RE.fullmatch(host):
            found[("domain", host)] = host

    for m in _UPI_RE.findall(text):
        found[("payment_handle", m.lower())] = m

    for m in _EMAIL_RE.findall(text):
        norm = m.lower()
        if ("payment_handle", norm) not in found:
            found[("email", norm)] = m

    for match in _DOMAIN_RE.finditer(text):
        dom = match.group(0).lower()
        if ("domain", dom) not in found and not any(
            k[0] == "email" and k[1].endswith("@" + dom) for k in found
        ):
            found[("domain", dom)] = match.group(0)

    for m in _IP_RE.findall(text):
        found[("ip", m)] = m

    for m in _PHONE_RE.findall(text):
        digits = re.sub(r"\D", "", m)
        if 10 <= len(digits) <= 15:
            found[("phone", digits)] = m.strip()

    for m in _EVM_WALLET_RE.findall(text):
        found[("wallet", m.lower())] = m

    for m in _CVE_RE.findall(text):
        found[("vuln_id", m.upper())] = m.upper()

    return [
        {"indicator_type": k[0], "normalized_value": k[1], "display_value": v}
        for k, v in sorted(found.items())
    ]


def classify_text(title: str, description: str, declared_category: str) -> tuple[str, dict[str, int]]:
    combined = _normalize_text(f"{title} {description}")
    scores: dict[str, int] = {}
    for cat, kws in _CATEGORY_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in combined)
        if hits > 0:
            scores[cat] = hits
    if not scores:
        return declared_category, {declared_category: 1}
    best = max(scores.items(), key=lambda item: item[1])[0]
    return best, scores


def analyze_suspicious_signals(
    *,
    title: str,
    description: str,
    indicators: list[dict],
    recent_same_author_count: int,
    exact_dup_count: int,
) -> tuple[float, list[dict]]:
    """Evaluate potential false/spam/coordinated report signals (explainable; never auto-rejects)."""
    signals: list[dict] = []
    score = 0.0

    tokens = _tokenize(f"{title} {description}")
    unique_ratio = len(set(tokens)) / max(1, len(tokens))
    if len(tokens) >= 8 and unique_ratio < 0.35:
        signals.append({
            "signal": "low_lexical_diversity",
            "weight": 30,
            "explanation": "Repeated identical words or template filler detected.",
        })
        score += 30.0

    if re.search(r"(.)\1{6,}", description):
        signals.append({
            "signal": "character_repetition_anomaly",
            "weight": 25,
            "explanation": "Unusual repeated character sequence in description.",
        })
        score += 25.0

    if recent_same_author_count >= 3:
        signals.append({
            "signal": "high_submission_burst",
            "weight": 25,
            "explanation": f"Reporter submitted {recent_same_author_count} reports in the last hour.",
        })
        score += 25.0

    if exact_dup_count > 0 and recent_same_author_count >= 2:
        signals.append({
            "signal": "repeated_exact_payload",
            "weight": 25,
            "explanation": "Exact duplicate text submitted repeatedly.",
        })
        score += 25.0

    if len(tokens) < 6 and not indicators:
        signals.append({
            "signal": "low_specificity_no_indicators",
            "weight": 15,
            "explanation": "Very brief narrative without extractable indicators.",
        })
        score += 15.0

    return min(100.0, round(score, 2)), signals


def run_report_analysis(
    cur,
    *,
    report_id: uuid.UUID,
    requested_by: uuid.UUID | None,
    request_id: str,
    advance_status: bool = True,
) -> dict:
    """Execute the full shared AI analysis pipeline for a report inside a DB transaction."""
    report = fetch_one(
        cur,
        """
        select id, reporter_user_id, category, title, description, channel,
               is_ongoing, submission_status, submitted_at
        from network.reports where id = %s
        """,
        (report_id,),
    )
    if report is None:
        raise AppError(
            code=ErrorCodes.RESOURCE_NOT_FOUND,
            message="Report not found.",
            status_code=404,
        )

    combined_text = f"{report['title']}\n{report['description']}"
    content_sha256 = hashlib.sha256(_normalize_text(combined_text).encode("utf-8")).hexdigest()

    # 1. Create analysis job
    job_id = uuid.uuid4()
    cur.execute(
        """
        insert into intelligence.analysis_jobs
            (id, subject_report_id, job_type, status, requested_by,
             model_name, model_version, prompt_version, attempt_count, started_at)
        values (%s, %s, 'full_pipeline', 'running', %s, %s, %s, %s, 1, now())
        """,
        (job_id, report_id, requested_by, MODEL_NAME, MODEL_VERSION, PROMPT_VERSION),
    )

    # 2. Extract and persist indicators + observations
    indicators = extract_indicators(combined_text)
    indicator_ids: list[uuid.UUID] = []
    for ind in indicators:
        row = fetch_one(
            cur,
            """
            insert into intelligence.indicators
                (indicator_type, normalized_value, display_value, confidence,
                 status, sensitivity, first_seen_at, last_seen_at)
            values (%s, %s, %s, 70.00, 'observed', 'restricted', now(), now())
            on conflict (indicator_type, normalized_value) do update
                set last_seen_at = now(),
                    status = case
                        when intelligence.indicators.status = 'observed' then 'candidate'
                        else intelligence.indicators.status
                    end
            returning id
            """,
            (ind["indicator_type"], ind["normalized_value"], ind["display_value"]),
        )
        ind_id = row["id"]
        indicator_ids.append(ind_id)
        cur.execute(
            """
            insert into intelligence.indicator_observations
                (indicator_id, report_id, observed_at, extraction_method)
            values (%s, %s, now(), 'regex_normalizer_v1')
            """,
            (ind_id, report_id),
        )

    # 3. Exact, fuzzy & semantic duplicate matching against prior reports & public threats
    other_reports = fetch_all(
        cur,
        """
        select r.id, r.title, r.description, r.category,
               (select ar.content_sha256 from intelligence.analysis_results ar
                where ar.report_id = r.id order by ar.created_at desc limit 1) as sha
        from network.reports r
        where r.id <> %s
        order by r.submitted_at desc
        limit 50
        """,
        (report_id,),
    )
    threats = fetch_all(
        cur,
        "select id, threat_id, title, summary, threat_type from network.threats limit 50",
    )

    q_tokens = _tokenize(combined_text)
    q_ngrams = _char_ngrams(combined_text)
    corpus_docs = [_tokenize(f"{r['title']} {r['description']}") for r in other_reports] + [
        _tokenize(f"{t['title']} {t['summary']}") for t in threats
    ]

    duplicate_candidates: list[dict] = []
    exact_dup_count = 0
    for r in other_reports:
        cand_text = f"{r['title']} {r['description']}"
        is_exact = r.get("sha") == content_sha256 or _normalize_text(cand_text) == _normalize_text(combined_text)
        if is_exact:
            exact_dup_count += 1
        fuzzy = round(_jaccard_similarity(q_ngrams, _char_ngrams(cand_text)), 2)
        semantic = _tfidf_cosine(q_tokens, _tokenize(cand_text), corpus_docs)
        combined_sim = 100.0 if is_exact else round(0.45 * fuzzy + 0.55 * semantic, 2)
        if is_exact or combined_sim >= 35.0:
            duplicate_candidates.append({
                "target_type": "report",
                "target_id": str(r["id"]),
                "title": r["title"],
                "exact_match": is_exact,
                "fuzzy_score": fuzzy,
                "semantic_score": semantic,
                "combined_score": combined_sim,
            })

    max_threat_sim = 0.0
    matched_threats: list[dict] = []
    for t in threats:
        t_text = f"{t['title']} {t['summary']}"
        fuzzy = round(_jaccard_similarity(q_ngrams, _char_ngrams(t_text)), 2)
        semantic = _tfidf_cosine(q_tokens, _tokenize(t_text), corpus_docs)
        sim = round(0.4 * fuzzy + 0.6 * semantic, 2)
        if sim > max_threat_sim:
            max_threat_sim = sim
        if sim >= 25.0 or t["threat_type"] == report["category"]:
            matched_threats.append({
                "threat_id": str(t["id"]),
                "threat_ref": t["threat_id"],
                "title": t["title"],
                "similarity_score": sim,
            })

    duplicate_candidates.sort(key=lambda c: c["combined_score"], reverse=True)
    duplicate_candidates = duplicate_candidates[:5]
    duplicate_score = duplicate_candidates[0]["combined_score"] if duplicate_candidates else 0.0

    # 4. Evidence & screenshot reuse detection via SHA-256
    evidence_reuse_matches = fetch_all(
        cur,
        """
        select e1.id as evidence_id, e1.sha256_hex, e2.report_id as matched_report_id
        from network.report_evidence e1
        join network.report_evidence e2
          on e1.sha256_hex = e2.sha256_hex
         and e2.report_id <> e1.report_id
        where e1.report_id = %s and e1.sha256_hex is not null
        """,
        (report_id,),
    )
    evidence_reuse_score = min(100.0, float(len(evidence_reuse_matches) * 50.0))

    # 5. Indicator correlation across other reports
    correlated_reports = []
    if indicator_ids:
        correlated_reports = fetch_all(
            cur,
            """
            select distinct io.report_id, i.indicator_type, i.normalized_value
            from intelligence.indicator_observations io
            join intelligence.indicators i on i.id = io.indicator_id
            where io.indicator_id = any(%s)
              and io.report_id is not null
              and io.report_id <> %s
            limit 20
            """,
            (indicator_ids, report_id),
        )
        # Link correlated threat if shared indicators exist
        for mt in matched_threats[:2]:
            if mt["similarity_score"] >= 35.0:
                cur.execute(
                    """
                    insert into network.report_threat_links (report_id, threat_id, link_reason, linked_by)
                    values (%s, %s, %s, %s)
                    on conflict do nothing
                    """,
                    (
                        report_id,
                        uuid.UUID(mt["threat_id"]),
                        f"AI baseline correlation ({mt['similarity_score']}% similarity)",
                        requested_by,
                    ),
                )

    # 6. Suspicious / false-report analysis
    recent_count_row = None
    if report["reporter_user_id"]:
        recent_count_row = fetch_one(
            cur,
            """
            select count(*) as c from network.reports
            where reporter_user_id = %s and submitted_at >= now() - interval '1 hour'
            """,
            (report["reporter_user_id"],),
        )
    recent_author_count = recent_count_row["c"] if recent_count_row else 0
    suspicious_score, suspicious_signals = analyze_suspicious_signals(
        title=report["title"],
        description=report["description"],
        indicators=indicators,
        recent_same_author_count=recent_author_count,
        exact_dup_count=exact_dup_count,
    )

    # 7. Classification, novelty, and separate severity / confidence / priority scores
    predicted_category, keyword_hits = classify_text(
        report["title"], report["description"], report["category"]
    )
    novelty_score = round(
        min(100.0, max(10.0, (100.0 - max_threat_sim) * 0.75 + (15.0 if indicators else 0.0))),
        2,
    )
    is_emerging = novelty_score >= 65.0 and duplicate_score < 50.0

    sev_numeric = 40.0
    if report["category"] in _HIGH_SEVERITY_CATEGORIES or predicted_category in _HIGH_SEVERITY_CATEGORIES:
        sev_numeric += 25.0
    if report["is_ongoing"] == "yes":
        sev_numeric += 20.0
    if len(indicators) >= 2:
        sev_numeric += 10.0
    sev_numeric = min(100.0, sev_numeric)
    severity_label = (
        "critical" if sev_numeric >= 85
        else "high" if sev_numeric >= 65
        else "medium" if sev_numeric >= 40
        else "low"
    )

    confidence_score = round(
        max(
            5.0,
            min(
                98.0,
                45.0
                + min(25.0, len(q_tokens) * 0.6)
                + min(20.0, len(indicators) * 8.0)
                + (8.0 if keyword_hits.get(predicted_category, 0) >= 2 else 0.0)
                - (suspicious_score * 0.45),
            ),
        ),
        2,
    )

    review_priority_score = round(
        min(
            100.0,
            0.40 * sev_numeric
            + 0.20 * (100.0 if report["is_ongoing"] == "yes" else 30.0)
            + 0.15 * novelty_score
            + 0.15 * max(evidence_reuse_score, suspicious_score)
            + 0.10 * min(100.0, len(correlated_reports) * 25.0),
        ),
        2,
    )

    reason_codes = []
    if is_emerging:
        reason_codes.append("EMERGING_SCAM_PATTERN")
    if duplicate_score >= 75.0:
        reason_codes.append("POTENTIAL_DUPLICATE")
    if evidence_reuse_score > 0:
        reason_codes.append("EVIDENCE_HASH_REUSED")
    if suspicious_score >= 30.0:
        reason_codes.append("SUSPICIOUS_REPORT_SIGNALS")
    if correlated_reports:
        reason_codes.append("SHARED_INDICATOR_CORRELATION")
    if not reason_codes:
        reason_codes.append("BASELINE_TRIAGE_COMPLETE")

    local_summary = (
        f"Classified as '{predicted_category}' (severity={severity_label}, "
        f"confidence={confidence_score}%, priority={review_priority_score}/100, "
        f"novelty={novelty_score}%, duplicate={duplicate_score}%). "
        f"Extracted {len(indicators)} indicator(s)."
    )
    hybrid = enrich_with_hybrid_ai(
        category=predicted_category,
        title=report["title"],
        description=report["description"],
        local_summary=local_summary,
    )
    summary = hybrid["summary"]
    provenance = {
        "model_name": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "prompt_version": PROMPT_VERSION,
        "source_report_id": str(report_id),
        "content_sha256": content_sha256,
        "human_verification_required": True,
        "gateway_mode": hybrid["gateway_mode"],
        "provider_used": hybrid["provider_used"],
        "pii_scrubbed_for_external": hybrid["pii_scrubbed"],
        "fallback_reason": hybrid["fallback_reason"],
    }
    explainability = {
        "predicted_category": predicted_category,
        "declared_category": report["category"],
        "keyword_hits": keyword_hits,
        "is_emerging_pattern": is_emerging,
        "severity_numeric": sev_numeric,
        "correlated_report_ids": [str(c["report_id"]) for c in correlated_reports],
        "matched_threats": matched_threats[:5],
        "recommended_checks": hybrid["recommended_checks"],
        "ai_policy": "Advisory triage only; AI never verifies, rejects, or declares guilt.",
    }

    result_id = uuid.uuid4()
    cur.execute(
        """
        insert into intelligence.analysis_results
            (id, job_id, report_id, result_version, classification, severity, confidence,
             summary, extracted_entities, reason_codes, content_sha256, novelty_score,
             duplicate_score, suspicious_report_score, evidence_reuse_score,
             review_priority_score, duplicate_candidates, suspicious_signals,
             evidence_reuse_matches, provenance, explainability)
        values (%s, %s, %s, 1, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            result_id,
            job_id,
            report_id,
            predicted_category,
            severity_label,
            confidence_score,
            summary,
            json.dumps(indicators),
            json.dumps(reason_codes),
            content_sha256,
            novelty_score,
            duplicate_score,
            suspicious_score,
            evidence_reuse_score,
            review_priority_score,
            json.dumps(duplicate_candidates),
            json.dumps(suspicious_signals),
            json.dumps([
                {"evidence_id": str(m["evidence_id"]), "matched_report_id": str(m["matched_report_id"])}
                for m in evidence_reuse_matches
            ]),
            json.dumps(provenance),
            json.dumps(explainability),
        ),
    )

    cur.execute(
        "update intelligence.analysis_jobs set status = 'succeeded', completed_at = now() where id = %s",
        (job_id,),
    )

    # AI may move 'submitted' -> 'ai_analyzed' ONLY; never 'verified' or 'rejected'
    if advance_status:
        cur.execute(
            "update network.reports set submission_status = 'ai_analyzed'"
            " where id = %s and submission_status = 'submitted'",
            (report_id,),
        )

    write_audit(
        cur,
        actor_id=requested_by,
        actor_type="user" if requested_by else "system",
        action="intelligence.analyzed",
        resource_type="analysis_result",
        resource_id=result_id,
        request_id=request_id,
        metadata={
            "report_id": str(report_id),
            "predicted_category": predicted_category,
            "review_priority_score": review_priority_score,
        },
    )
    write_outbox(
        cur,
        event_type="intelligence.report_analyzed",
        aggregate_type="report",
        aggregate_id=report_id,
        payload={"result_id": str(result_id), "severity": severity_label},
    )

    return {
        "job_id": str(job_id),
        "result_id": str(result_id),
        "report_id": str(report_id),
        "classification": predicted_category,
        "severity": severity_label,
        "confidence_score": confidence_score,
        "novelty_score": novelty_score,
        "duplicate_score": duplicate_score,
        "suspicious_report_score": suspicious_score,
        "evidence_reuse_score": evidence_reuse_score,
        "review_priority_score": review_priority_score,
        "is_emerging_pattern": is_emerging,
        "indicators": indicators,
        "duplicate_candidates": duplicate_candidates,
        "suspicious_signals": suspicious_signals,
        "evidence_reuse_matches": [
            {"evidence_id": str(m["evidence_id"]), "matched_report_id": str(m["matched_report_id"])}
            for m in evidence_reuse_matches
        ],
        "correlated_reports": [
            {
                "report_id": str(c["report_id"]),
                "indicator_type": c["indicator_type"],
                "normalized_value": c["normalized_value"],
            }
            for c in correlated_reports
        ],
        "reason_codes": reason_codes,
        "provenance": provenance,
        "explainability": explainability,
        "summary": summary,
    }
