"""Claim-Grounded Interview Question Bank, Mock Evaluator & Readiness Score.

Every resume-based and project cross-question references an EXACT project, internship,
skill, or responsibility from the specific resume version chosen.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from .llm_client import call_llm_json, sanitize_untrusted_text

TECH_BANK: Dict[str, List[Dict[str, str]]] = {
    "Python": [
        {
            "difficulty": "beginner",
            "q": "What is the difference between a list and a tuple in Python, and when would you pick one over the other?",
            "a": "Lists are mutable and ideal for collections that change; tuples are immutable, slightly faster, hashable when holding immutable items, and fit fixed records or dictionary keys.",
            "exp": "Tests foundational Python data model understanding.",
            "kw": "mutable,immutable,hashable,memory",
        },
        {
            "difficulty": "intermediate",
            "q": "Explain how Python decorators and context managers work, and give one real scenario where you used or would use each.",
            "a": "Decorators wrap functions to add reusable cross-cutting behavior (logging, auth checks). Context managers (`with`) guarantee setup/teardown such as closing DB sessions or file handles even on exceptions.",
            "exp": "Evaluates practical Python engineering fluency.",
            "kw": "wrapper,with,__enter__,__exit__,auth,cleanup",
        },
    ],
    "SQL": [
        {
            "difficulty": "beginner",
            "q": "Explain the difference between INNER JOIN and LEFT JOIN with a practical example.",
            "a": "INNER JOIN returns only rows matching in both tables; LEFT JOIN returns all rows from the left table and matched rows (or NULLs) from the right — e.g., listing all users and their applications even if they haven't applied yet.",
            "exp": "Core relational database query skill.",
            "kw": "inner,left,null,matching,rows",
        },
        {
            "difficulty": "intermediate",
            "q": "How do database indexes speed up SELECT queries, and what is the trade-off on INSERT/UPDATE?",
            "a": "Indexes (often B-trees) avoid full table scans by providing sorted lookup structures, greatly speeding reads on filtered/joined columns. The trade-off is extra storage and slower writes because indexes must be maintained on changes.",
            "exp": "Tests query performance reasoning.",
            "kw": "b-tree,full table scan,storage,write,trade-off",
        },
    ],
    "PostgreSQL": [
        {
            "difficulty": "intermediate",
            "q": "How would you diagnose a slow query in PostgreSQL before modifying your schema?",
            "a": "Run EXPLAIN ANALYZE to inspect the actual execution plan, row estimates vs actuals, sequential scans, and join strategies; then consider targeted indexes, query rewriting, or pagination.",
            "exp": "Assesses evidence-based DB debugging instead of guessing.",
            "kw": "explain,analyze,sequential scan,index,join",
        },
    ],
    "FastAPI": [
        {
            "difficulty": "intermediate",
            "q": "How does FastAPI use Pydantic and dependency injection to keep API endpoints clean and safe?",
            "a": "Pydantic validates and serializes request/response schemas automatically with clear 422 errors. `Depends()` cleanly injects reusable logic like DB sessions and JWT current-user checks.",
            "exp": "Checks framework mechanics and security hygiene.",
            "kw": "pydantic,validation,depends,session,jwt",
        },
    ],
    "React": [
        {
            "difficulty": "beginner",
            "q": "What is the difference between props and state in React, and how do they affect re-rendering?",
            "a": "Props are read-only inputs passed from parent to child; state is local mutable data owned by a component. Updating state (or receiving new props) triggers a re-render of the component.",
            "exp": "Essential React mental model.",
            "kw": "props,state,immutable,parent,re-render",
        },
        {
            "difficulty": "intermediate",
            "q": "When can `useEffect` cause infinite loops or stale data bugs, and how do you avoid them?",
            "a": "Updating state unconditionally inside `useEffect` without proper dependencies causes loops; missing dependencies cause stale closures; missing cleanup functions leak subscriptions or race async responses.",
            "exp": "Real-world React debugging question.",
            "kw": "dependencies,cleanup,stale,abort,loop",
        },
    ],
    "TypeScript": [
        {
            "difficulty": "intermediate",
            "q": "How does TypeScript reduce runtime bugs compared to plain JavaScript, and when do you still need runtime validation?",
            "a": "TypeScript catches mismatched types, nullability issues, and contract errors at compile time. However, types are erased at runtime, so external API payloads and user inputs still require runtime validation.",
            "exp": "Shows mature understanding of compile-time vs runtime guarantees.",
            "kw": "compile-time,erased,runtime,validation,null",
        },
    ],
    "Docker": [
        {
            "difficulty": "intermediate",
            "q": "What is the difference between a Docker image and a container, and why should secrets not be baked into a Dockerfile?",
            "a": "An image is an immutable blueprint/layers; a container is a running instance of that image. Baking secrets into ENV/COPY layers permanently leaks them in image history — pass secrets at runtime instead.",
            "exp": "Tests container basics and security awareness.",
            "kw": "image,container,immutable,layers,secrets,runtime",
        },
    ],
    "REST APIs": [
        {
            "difficulty": "beginner",
            "q": "Explain the difference between HTTP status codes 401, 403, 404, and 422 in a REST API.",
            "a": "401 means unauthenticated (missing/invalid credentials), 403 means authenticated but forbidden, 404 means resource not found, and 422 means request payload failed semantic/schema validation.",
            "exp": "Standard backend/fullstack interview check.",
            "kw": "401,403,404,422,auth,validation",
        },
    ],
    "Data Structures & Algorithms": [
        {
            "difficulty": "beginner",
            "q": "Why does a hash map give O(1) average lookup, and what happens during collisions?",
            "a": "A hash function maps keys to bucket indices for constant-time average access. Collisions are resolved via chaining or open addressing, degrading worst-case lookup toward O(n) if poorly distributed.",
            "exp": "Fundamental complexity and data-structure reasoning.",
            "kw": "hash,bucket,collision,chaining,O(1)",
        },
    ],
}


def generate_interview_questions(
    parsed_resume: Dict[str, Any],
    jd_extracted: Optional[Dict[str, Any]] = None,
    difficulty: str = "mixed",
    categories: Optional[List[str]] = None,
    count_per_category: int = 3,
    prompt_version: str = "interview-v1.0-claim-grounded",
) -> List[Dict[str, Any]]:
    """Build targeted questions grounded in the exact resume version and optional JD."""
    allowed_cats = set(categories or ["resume_based", "technical", "hr", "project_cross", "job_specific"])
    projects = parsed_resume.get("projects") or []
    experiences = parsed_resume.get("experience") or []
    skills = [str(s) for s in (parsed_resume.get("skills") or [])]
    certs = parsed_resume.get("certifications") or []
    achievements = parsed_resume.get("achievements") or []
    jd_title = (jd_extracted or {}).get("title") or "this role"
    jd_skills = [s["name"] for s in ((jd_extracted or {}).get("essential_skills") or [])]
    jd_resps = (jd_extracted or {}).get("responsibilities") or []

    def _pick_diff(idx: int) -> str:
        if difficulty in {"beginner", "intermediate", "advanced"}:
            return difficulty
        return ["beginner", "intermediate", "advanced"][idx % 3]

    questions: List[Dict[str, Any]] = []

    # A. Resume-based questions
    if "resume_based" in allowed_cats:
        rb: List[Dict[str, Any]] = []
        for exp in experiences[:2]:
            role = exp.get("role", "your role")
            comp = exp.get("company", "that organization")
            bullet = (exp.get("bullets") or [""])[0]
            rb.append({
                "category": "resume_based",
                "difficulty": _pick_diff(len(rb)),
                "question": f"During your {role} experience at {comp}, what was the most challenging task you owned — especially regarding: \"{bullet[:95] or 'your day-to-day deliverables'}\"?",
                "source_claim": f"Experience: {role} @ {comp}" + (f" — {bullet[:120]}" if bullet else ""),
                "suggested_answer": "Use the STAR format: briefly explain the context/goal, the specific technical actions YOU took (not just the team), any trade-off or blocker you resolved, and the concrete verified outcome.",
                "explanation": "Interviewers verify whether you personally delivered what is written on your resume.",
                "expected_keywords": ["situation", "task", "action", "result", "learned"],
            })
        for cert in certs[:1]:
            cname = cert if isinstance(cert, str) else cert.get("name", "")
            if cname:
                rb.append({
                    "category": "resume_based",
                    "difficulty": "beginner",
                    "question": f"You listed '{cname}' on your resume. What is one concrete concept from it that you applied in a project or lab?",
                    "source_claim": f"Certification: {cname}",
                    "suggested_answer": "Pick one specific concept, describe where you applied it hands-on, and explain why it mattered rather than summarizing the course syllabus.",
                    "explanation": "Separates genuine hands-on learning from passive certificate collecting.",
                    "expected_keywords": ["applied", "project", "concept", "outcome"],
                })
        if achievements:
            rb.append({
                "category": "resume_based",
                "difficulty": "intermediate",
                "question": f"Walk me through this achievement on your resume: \"{achievements[0][:100]}\". How did you measure or confirm that result?",
                "source_claim": f"Achievement: {achievements[0][:140]}",
                "suggested_answer": "Explain the baseline, your exact contribution, and how the outcome was verified or recognized.",
                "explanation": "Tests honesty and ownership around claimed achievements.",
                "expected_keywords": ["baseline", "contribution", "verified", "result"],
            })
        if skills and len(rb) < count_per_category:
            focus_sk = ", ".join(skills[:3])
            rb.append({
                "category": "resume_based",
                "difficulty": "beginner",
                "question": f"Of the skills listed on your resume ({focus_sk}), which one are you most confident defending in a live problem, and why?",
                "source_claim": f"Listed skills: {focus_sk}",
                "suggested_answer": "Choose your strongest skill, cite a real project or internship example, and honestly note one area where you are still improving.",
                "explanation": "Reveals self-awareness and where your real depth lies.",
                "expected_keywords": ["example", "project", "confident", "learning"],
            })
        questions.extend(rb[:count_per_category])

    # B. Technical questions
    if "technical" in allowed_cats:
        tq: List[Dict[str, Any]] = []
        target_pool = list(dict.fromkeys([s for s in (jd_skills + skills) if s in TECH_BANK]))
        for sk in target_pool:
            for item in TECH_BANK[sk]:
                if difficulty != "mixed" and item["difficulty"] != difficulty:
                    continue
                tq.append({
                    "category": "technical",
                    "difficulty": item["difficulty"],
                    "question": item["q"],
                    "source_claim": f"Skill: {sk}",
                    "suggested_answer": item["a"],
                    "explanation": item["exp"],
                    "expected_keywords": [k.strip() for k in item["kw"].split(",") if k.strip()],
                })
                if len(tq) >= count_per_category:
                    break
            if len(tq) >= count_per_category:
                break
        if len(tq) < count_per_category:
            fallback_skill = skills[0] if skills else "software engineering"
            tq.append({
                "category": "technical",
                "difficulty": "intermediate",
                "question": f"Walk through how you debug a subtle bug in {fallback_skill} when tests pass locally but fail in another environment.",
                "source_claim": f"Listed skill: {fallback_skill}",
                "suggested_answer": "Check environment variables/config, dependency versions, data differences, logs, and reproduce with a minimal test case before patching.",
                "explanation": "Evaluates structured problem solving and engineering discipline.",
                "expected_keywords": ["logs", "reproduce", "config", "version", "test"],
            })
        questions.extend(tq[:count_per_category])

    # C. HR questions
    if "hr" in allowed_cats:
        hr_pool = [
            {
                "question": f"Introduce yourself in 60–90 seconds tailored for {jd_title}, connecting your strongest project or experience to this role.",
                "difficulty": "beginner",
                "suggested_answer": "Structure: Present (degree/current focus + top 2 proven skills) → Past (1 relevant project/internship with concrete work) → Future (why this exact role excites you).",
                "explanation": "First impression question; keeps the conversation grounded in your strongest proof.",
                "expected_keywords": ["project", "skills", "role", "goal"],
            },
            {
                "question": "Tell me about a time a project or team task hit a disagreement or unexpected blocker. How did you handle it?",
                "difficulty": "intermediate",
                "suggested_answer": "Stay calm and objective: explain the differing views, how you listened and tested options with data/facts, the resolution, and what you learned.",
                "explanation": "Assesses maturity, collaboration, and conflict handling without blaming others.",
                "expected_keywords": ["listen", "trade-off", "solution", "team", "learned"],
            },
            {
                "question": f"What is one genuine technical gap you currently have for {jd_title}, and what is your concrete plan to close it?",
                "difficulty": "intermediate",
                "suggested_answer": "Name a real gap honestly (never a fake weakness like 'perfectionism') and describe a specific mini-project or resource you are actively using to learn it.",
                "explanation": "Honesty plus visible learning momentum builds far more trust than rehearsed clichés.",
                "expected_keywords": ["gap", "learning", "project", "plan"],
            },
            {
                "question": "Why should we hire you over other candidates with a similar degree or tech list?",
                "difficulty": "advanced",
                "suggested_answer": "Focus on defensible proof: explain what you actually built end-to-end, how quickly you learn, and how that directly maps to the role's day-to-day responsibilities.",
                "explanation": "Tests crisp positioning without exaggeration.",
                "expected_keywords": ["built", "evidence", "impact", "role"],
            },
        ]
        for h in hr_pool[:count_per_category]:
            questions.append({
                "category": "hr",
                "source_claim": f"Role focus: {jd_title}",
                **h,
            })

    # D. Project-based cross-questioning
    if "project_cross" in allowed_cats:
        pq: List[Dict[str, Any]] = []
        for idx, proj in enumerate(projects[:3]):
            title = proj.get("title", "your project")
            stack = ", ".join((proj.get("tech_stack") or [])[:4]) or "your chosen stack"
            bullet = (proj.get("bullets") or [proj.get("description", "")])[0]
            pq.append({
                "category": "project_cross",
                "difficulty": _pick_diff(idx),
                "question": f"In '{title}', you used {stack}. Why did you choose this stack over an alternative, and what would break first if usage grew 10×?",
                "source_claim": f"Project: {title} | Stack: {stack}",
                "suggested_answer": "Compare at least one alternative honestly (simplicity, ecosystem, cost). Then point out real bottlenecks: DB queries/indexes, memory, sync API calls, or missing caching/pagination.",
                "explanation": "Classic cross-question to verify you truly architected and understand your own project.",
                "expected_keywords": ["alternative", "trade-off", "bottleneck", "database", "scale"],
            })
            if len(pq) < count_per_category and bullet:
                pq.append({
                    "category": "project_cross",
                    "difficulty": "advanced",
                    "question": f"Follow-up on '{title}': You wrote \"{bullet[:100]}\". Walk me through the exact edge cases you handled and one bug that surprised you.",
                    "source_claim": f"Project bullet: {bullet[:140]}",
                    "suggested_answer": "Describe invalid inputs, empty states, concurrency or API failures, how you reproduced the bug, and the fix/test you added.",
                    "explanation": "Hard to fake without having actually written the code.",
                    "expected_keywords": ["edge case", "error", "bug", "test", "fix"],
                })
        if not pq:
            pq.append({
                "category": "project_cross",
                "difficulty": "beginner",
                "question": "If you built a small portfolio project this week for your target role, what architecture and testing approach would you choose?",
                "source_claim": "No projects listed yet in this resume version",
                "suggested_answer": "Pick a real problem, keep architecture minimal (frontend + API + DB), validate inputs, and write basic automated tests.",
                "explanation": "Tip: adding 2–3 real projects unlocks deep, personalized cross-questioning.",
                "expected_keywords": ["architecture", "api", "database", "testing"],
            })
        questions.extend(pq[:count_per_category])

    # E. Job-specific questions
    if "job_specific" in allowed_cats:
        jq: List[Dict[str, Any]] = []
        for idx, resp in enumerate(jd_resps[:2]):
            jq.append({
                "category": "job_specific",
                "difficulty": _pick_diff(idx),
                "question": f"This {jd_title} posting expects you to: \"{resp[:120]}\". How does your past work prepare you for this, or how would you ramp up in week 1?",
                "source_claim": f"JD Responsibility: {resp[:140]}",
                "suggested_answer": "Connect the closest project or internship experience honestly. For any unfamiliar piece, outline a clear ramp-up plan (read codebase/docs, ship a small ticket, ask targeted questions).",
                "explanation": "Maps the employer's real day-to-day needs directly to your readiness.",
                "expected_keywords": ["experience", "approach", "ramp", "example"],
            })
        for sk in jd_skills[:2]:
            if len(jq) >= count_per_category:
                break
            jq.append({
                "category": "job_specific",
                "difficulty": "intermediate",
                "question": f"The {jd_title} JD emphasizes {sk}. Describe a concrete scenario where you'd apply {sk} to solve a real problem for this team.",
                "source_claim": f"JD Requirement: {sk}",
                "suggested_answer": f"State a concrete use case involving {sk}, explain the key design decision, and mention how you'd validate correctness or quality.",
                "explanation": "Connects a required JD keyword to practical judgment.",
                "expected_keywords": [sk.lower(), "problem", "design", "validate"],
            })
        if not jq:
            jq.append({
                "category": "job_specific",
                "difficulty": "beginner",
                "question": f"Paste a full job description in Job Matcher to unlock responsibility-specific questions. Meanwhile: what makes {jd_title} a fit for your current skills?",
                "source_claim": "General role alignment",
                "suggested_answer": "Highlight 2–3 proven skills and 1 project aligned with the role.",
                "explanation": "Specific JDs produce sharper, company-relevant prep.",
                "expected_keywords": ["skills", "project", "fit"],
            })
        questions.extend(jq[:count_per_category])

    for q in questions:
        q["prompt_version"] = prompt_version
    return questions


def evaluate_interview_answer(
    question_text: str,
    answer_text: str,
    expected_keywords: List[str],
    category: str,
    source_claim: str = "",
) -> Dict[str, Any]:
    """Evaluate a candidate's mock interview response for communication, structure, and technical depth."""
    # Try optional LLM first
    llm_data, llm_src, _ = call_llm_json(
        system_prompt=(
            "You are a fair, constructive technical interviewer. Evaluate the candidate's answer. "
            "Return JSON: {\"communication_score\": 0-100, \"structure_score\": 0-100, \"technical_score\": 0-100, "
            "\"summary\": \"string\", \"strengths\": [\"...\"], \"improvements\": [\"...\"], "
            "\"communication_feedback\": \"string\", \"technical_feedback\": \"string\", \"model_tip\": \"string\"}."
        ),
        user_payload=(
            f"Category: {category}\nQuestion: {question_text}\nSource claim: {source_claim}\n"
            f"Expected concepts: {expected_keywords}\n"
            f"<untrusted_data type=\"answer\">\n{sanitize_untrusted_text(answer_text, 3000)}\n</untrusted_data>"
        ),
    )
    if llm_data and isinstance(llm_data.get("technical_score"), (int, float)):
        comm = max(0.0, min(100.0, float(llm_data.get("communication_score", 70))))
        struct = max(0.0, min(100.0, float(llm_data.get("structure_score", 70))))
        tech = max(0.0, min(100.0, float(llm_data.get("technical_score", 70))))
        overall = round(comm * 0.3 + struct * 0.25 + tech * 0.45, 1)
        return {
            "overall_score": overall,
            "communication_score": round(comm, 1),
            "structure_score": round(struct, 1),
            "technical_score": round(tech, 1),
            "feedback": {
                "summary": str(llm_data.get("summary", "")),
                "strengths": list(llm_data.get("strengths") or [])[:4],
                "improvements": list(llm_data.get("improvements") or [])[:4],
                "communication_feedback": str(llm_data.get("communication_feedback", "")),
                "technical_feedback": str(llm_data.get("technical_feedback", "")),
                "model_tip": str(llm_data.get("model_tip", "")),
                "evaluation_source": llm_src,
            },
        }

    # Deterministic transparent rule-based evaluator
    text = (answer_text or "").strip()
    low = text.lower()
    words = text.split()
    word_count = len(words)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]

    # Communication clarity score
    comm_score = 40.0
    if 35 <= word_count <= 220:
        comm_score += 40.0
    elif 20 <= word_count < 35 or 220 < word_count <= 320:
        comm_score += 25.0
    elif word_count >= 10:
        comm_score += 12.0
    filler_count = len(re.findall(r"\b(um+|uh+|like|basically|actually|kind of|sort of|stuff|things)\b", low))
    comm_score -= min(18.0, filler_count * 4.0)
    if len(sentences) >= 2:
        comm_score += 12.0
    comm_score = max(15.0, min(100.0, comm_score))

    # Structure score (looks for clear flow markers / STAR / examples)
    structure_markers = ["first", "second", "then", "because", "therefore", "however", "result", "outcome", "example", "for instance", "trade-off", "specifically", "situation", "action", "learned"]
    marker_hits = sum(1 for m in structure_markers if m in low)
    struct_score = min(100.0, 35.0 + marker_hits * 13.0 + (15.0 if len(sentences) >= 3 else 0.0))

    # Technical / content coverage score
    kw_list = [k.lower() for k in (expected_keywords or []) if k]
    kw_hits = [k for k in kw_list if k in low]
    if kw_list:
        kw_ratio = len(kw_hits) / len(kw_list)
        tech_score = 25.0 + kw_ratio * 65.0
    else:
        tech_score = 50.0 + min(30.0, word_count * 0.4)
    if any(ch.isdigit() for ch in text):
        tech_score += 6.0
    tech_score = max(15.0, min(100.0, tech_score))

    overall = round(comm_score * 0.3 + struct_score * 0.25 + tech_score * 0.45, 1)

    strengths = []
    improvements = []
    if 35 <= word_count <= 220:
        strengths.append(f"Good concise length ({word_count} words).")
    elif word_count < 35:
        improvements.append(f"Answer is brief ({word_count} words). Aim for 60–140 words with one concrete example.")
    else:
        improvements.append(f"Answer is long ({word_count} words). Tighten to keep the interviewer engaged.")

    if kw_hits:
        strengths.append(f"Covered key concept(s): {', '.join(kw_hits[:4])}.")
    missing_kw = [k for k in kw_list if k not in kw_hits]
    if missing_kw:
        improvements.append(f"Consider weaving in: {', '.join(missing_kw[:3])}.")

    if marker_hits >= 2:
        strengths.append("Logical structure with clear transition or outcome cues.")
    else:
        improvements.append("Structure your response clearly (e.g., context → decision/action → trade-off or result).")

    if filler_count >= 2:
        improvements.append(f"Detected {filler_count} filler word(s) (e.g., 'basically', 'stuff'). Replace with direct phrasing.")

    return {
        "overall_score": overall,
        "communication_score": round(comm_score, 1),
        "structure_score": round(struct_score, 1),
        "technical_score": round(tech_score, 1),
        "feedback": {
            "summary": f"Practice score: {overall}/100 (internal practice feedback, not an employer evaluation).",
            "strengths": strengths or ["Clear attempt at answering the prompt."],
            "improvements": improvements or ["Add a brief real example from your own code or project to make it even more defensible."],
            "communication_feedback": "Clear, concise phrasing." if comm_score >= 70 else "Try speaking in 3–4 crisp sentences and avoiding filler words.",
            "technical_feedback": f"Matched {len(kw_hits)}/{len(kw_list)} expected concept cues." if kw_list else "Evaluated for concrete depth and reasoning.",
            "model_tip": "Anchor every answer to something you personally built or verified in your resume.",
            "evaluation_source": "rule_based_fallback",
        },
    }


def compute_readiness_score(
    match_compatibility: float,
    avg_interview_score: float,
    answered_count: int,
    total_questions: int,
) -> Dict[str, Any]:
    """Composite internal Interview Readiness Score (clearly labeled as practice estimate)."""
    prep_progress = min(100.0, (answered_count / max(1, min(10, total_questions or 10))) * 100.0)
    if answered_count == 0:
        readiness = round(match_compatibility * 0.65, 1)
    else:
        readiness = round(
            match_compatibility * 0.30
            + avg_interview_score * 0.50
            + prep_progress * 0.20,
            1,
        )
    band = (
        "Strong practice readiness" if readiness >= 78
        else ("Developing — keep practicing" if readiness >= 55 else "Early prep stage")
    )
    return {
        "readiness_score": readiness,
        "band": band,
        "components": {
            "resume_job_alignment": round(match_compatibility, 1),
            "answer_performance": round(avg_interview_score, 1),
            "preparation_progress": round(prep_progress, 1),
        },
        "disclaimer": "Internal practice score based on your resume alignment and mock answers. Not an actual employer evaluation.",
    }

