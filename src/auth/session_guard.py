"""Temporary auth helper for UX-2.4 governance QA — safe to delete with the PR."""

def require_org_scoped_session(org_id: int, session_org_id: int) -> bool:
    """Return True only when the session belongs to the same org."""
    if org_id <= 0 or session_org_id <= 0:
        return False
    return org_id == session_org_id
