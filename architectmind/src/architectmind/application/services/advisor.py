"""Deterministic engineering advice based on the request and curated references."""

import re

from architectmind.domain.models import Recommendation
from architectmind.knowledge.retrieval import KnowledgeRetriever


class AdvisorService:
    def __init__(self, knowledge: KnowledgeRetriever | None = None) -> None:
        self.knowledge = knowledge or KnowledgeRetriever()

    def advise(self, capability: str, project: str, experience_level: str = "intermediate") -> dict:
        matches = self.knowledge.retrieve(f"{capability} {project}")
        context = " ".join(doc.body for doc in matches)
        titles = [doc.title for doc in matches]
        recommendation = self._recommendation(capability, project, experience_level, context)
        return recommendation.model_copy(update={"references": titles}).model_dump()

    @staticmethod
    def review_code(
        code: str,
        language: str = "unspecified",
        review_focus: str = "correctness, security, maintainability",
    ) -> dict:
        """Run a small set of transparent static heuristics over supplied code."""
        checks = [
            (
                "critical",
                re.compile(r"\beval\s*\("),
                "Dynamic eval can execute attacker-controlled input.",
            ),
            (
                "high",
                re.compile(r"\bsubprocess\.[a-zA-Z_]+\([^\n]*shell\s*=\s*True"),
                "Shell execution can enable command injection; avoid shell mode or strictly constrain arguments.",
            ),
            (
                "high",
                re.compile(r"(?i)(api[_-]?key|secret|password)\s*=\s*['\"][^'\"]{8,}['\"]"),
                "Possible hard-coded credential; use a secret manager or environment configuration.",
            ),
            (
                "medium",
                re.compile(r"\bexcept\s*:\s*(?:pass\b)?"),
                "Bare exception handling can hide unexpected failures; catch expected exception types.",
            ),
            (
                "high",
                re.compile(r"\bpickle\.loads?\s*\("),
                "Unpickling untrusted data can execute code; use a safe data format for untrusted inputs.",
            ),
        ]
        findings = []
        for severity, pattern, message in checks:
            for match in pattern.finditer(code[:200_000]):
                line = code.count("\n", 0, match.start()) + 1
                findings.append({"severity": severity, "line": line, "finding": message})
        return {
            "scope": "Only supplied text was scanned; this is a heuristic review, not a complete security or correctness audit.",
            "language": language,
            "review_focus": review_focus,
            "findings": findings,
            "checks_run": [
                "dynamic eval",
                "shell=True subprocess",
                "possible hard-coded credentials",
                "bare exception handler",
                "pickle loading",
            ],
            "recommendation": "Review each finding in context and add language-aware static analysis and tests to CI.",
        }

    @staticmethod
    def _recommendation(capability: str, project: str, level: str, context: str) -> Recommendation:
        beginner = level == "beginner"
        project_lower = project.lower()
        if capability == "database":
            choice = "PostgreSQL for relational data; start with pgvector only if semantic retrieval is required."
            if any(word in project_lower for word in ("offline", "single user", "desktop")):
                choice = "SQLite for a local, single-user application; move to PostgreSQL when concurrent remote access is needed."
            tradeoffs = [
                "Relational constraints and transactions improve correctness.",
                "A separate database adds operational work; choose one only when its access pattern justifies it.",
            ]
        elif capability == "rag":
            choice = "Use a staged RAG pipeline: parse, chunk, embed, retrieve, optionally rerank, then answer with source citations. Begin with PostgreSQL + pgvector if you already use PostgreSQL."
            tradeoffs = [
                "Chunking and retrieval quality often matter more than adding another vector product.",
                "A hosted vector service can simplify scaling but adds cost and a separate dependency.",
            ]
        elif capability in {"ai", "langgraph", "multi-agent", "evaluation"}:
            choice = "Start with a deterministic workflow and one model call; introduce LangGraph when branching, durable state, retries, or human approval are real requirements."
            tradeoffs = [
                "More orchestration improves control but adds state, observability, and failure modes.",
                "Multi-agent designs can help independent parallel reviews, but add latency and coordination cost.",
            ]
        elif capability == "production":
            choice = "Prioritize explicit timeouts, bounded retries, structured logs, health checks, authentication, and tests for critical flows before adding more infrastructure."
            tradeoffs = [
                "Operational safeguards consume implementation time but reduce ambiguous failures.",
                "The right availability and scaling target depends on traffic and recovery requirements.",
            ]
        elif capability == "security":
            choice = "Treat external content as untrusted, validate inputs, keep secrets in environment-managed secret stores, and require an identity-aware auth design for multi-user access."
            tradeoffs = [
                "Security controls add integration work.",
                "A shared bearer token is only a private prototype gate, not multi-user OAuth.",
            ]
        else:
            choice = "Begin with a modular monolith and explicit module boundaries; split services only when independent scaling, ownership, or deployment needs justify the cost."
            tradeoffs = [
                "A modular monolith keeps local development and transactions simple.",
                "A monolith can become tightly coupled without clear ownership and dependency rules.",
            ]
        reasoning = [choice]
        if beginner:
            reasoning.append(
                "In simple terms: choose the smallest setup that safely covers the needs you have today."
            )
        elif level == "advanced":
            reasoning.append(
                "Validate the choice against failure modes, consistency needs, operational ownership, and measured load."
            )
        if context:
            reasoning.append(
                "Curated engineering guidance was retrieved for this request; see the references."
            )
        assumptions = [
            "The project details supplied are complete enough for an initial recommendation."
        ]
        if not project.strip():
            assumptions = ["No project context was provided; this is general guidance."]
        return Recommendation(
            recommendation=choice,
            reasoning=reasoning,
            trade_offs=tradeoffs,
            assumptions=assumptions,
        )
