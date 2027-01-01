"""Exact-call approval binding for Atticus."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from drl_ai_core import canonical_digest
from drl_protocol import ApprovalGrant, ToolCall, is_aware


class ApprovalService:
    """Create and verify task-scoped, expiring approval grants."""

    @staticmethod
    def digest(call: ToolCall) -> str:
        return canonical_digest(
            {
                "call_id": call.call_id,
                "tool_name": call.tool_name,
                "arguments": call.arguments,
                "risk_tier": int(call.risk_tier),
            }
        )

    def grant(
        self,
        call: ToolCall,
        *,
        session_id: str,
        actor_id: str,
        ttl_seconds: int = 300,
        now: datetime | None = None,
    ) -> ApprovalGrant:
        if ttl_seconds <= 0 or ttl_seconds > 3600:
            raise ValueError("Approval TTL must be between 1 and 3600 seconds")
        if not actor_id.strip() or not session_id.strip():
            raise ValueError("Approval requires an identified actor and session")
        issued_at = now or datetime.now(UTC)
        if not is_aware(issued_at):
            raise ValueError("Approval time must have a time zone")
        expires_at = issued_at + timedelta(seconds=ttl_seconds)
        digest = self.digest(call)
        # Everything that makes this approval different from another one for the
        # same call, so an audit can tell them apart.
        identity = canonical_digest(
            [
                digest,
                session_id,
                actor_id,
                issued_at.astimezone(UTC).isoformat(),
                expires_at.astimezone(UTC).isoformat(),
            ]
        )
        return ApprovalGrant(
            grant_id=f"grant-{identity[:16]}",
            call_digest=digest,
            session_id=session_id,
            actor_id=actor_id,
            expires_at=expires_at,
        )

    def verify(
        self,
        grant: ApprovalGrant | None,
        call: ToolCall,
        *,
        session_id: str,
        now: datetime | None = None,
    ) -> bool:
        if grant is None:
            return False
        checked_at = now or datetime.now(UTC)
        return grant.is_valid(
            call_digest=self.digest(call),
            session_id=session_id,
            at=checked_at,
        )
