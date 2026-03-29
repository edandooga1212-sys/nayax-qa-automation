"""
jira_client.py
Fetches Jira tickets via the Jira Cloud REST API.
Configure credentials in environment variables or pass them directly.

Environment variables:
    JIRA_URL    — e.g. https://yourcompany.atlassian.net
    JIRA_EMAIL  — your Atlassian account email
    JIRA_TOKEN  — API token from https://id.atlassian.net/manage-profile/security/api-tokens
"""
from __future__ import annotations

import os
from typing import Optional

try:
    import requests
except ImportError:
    requests = None  # type: ignore


class JiraClient:
    def __init__(
        self,
        base_url:  Optional[str] = None,
        email:     Optional[str] = None,
        api_token: Optional[str] = None,
    ):
        self.base_url  = (base_url  or os.getenv("JIRA_URL",   "")).rstrip("/")
        self.email     = email     or os.getenv("JIRA_EMAIL",  "")
        self.api_token = api_token or os.getenv("JIRA_TOKEN",  "")

        if not all([self.base_url, self.email, self.api_token]):
            raise EnvironmentError(
                "Jira credentials missing. Set JIRA_URL, JIRA_EMAIL, and JIRA_TOKEN "
                "as environment variables, or pass them to JiraClient()."
            )
        if requests is None:
            raise ImportError("The 'requests' library is required. Run: pip install requests")

    def _get(self, path: str) -> dict:
        url = f"{self.base_url}/rest/api/3/{path}"
        resp = requests.get(
            url,
            auth=(self.email, self.api_token),
            headers={"Accept": "application/json"},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()

    def get_ticket(self, ticket_id: str) -> dict:
        """
        Fetch a single issue and return a dict with:
          id, summary, description (plain text), status, issue_type
        """
        data = self._get(f"issue/{ticket_id}?fields=summary,description,status,issuetype")
        fields = data.get("fields", {})

        summary     = fields.get("summary", "")
        description = _extract_plain_text(fields.get("description") or {})
        status      = fields.get("status", {}).get("name", "")
        issue_type  = fields.get("issuetype", {}).get("name", "")

        return {
            "id":          ticket_id,
            "summary":     summary,
            "description": description,
            "status":      status,
            "issue_type":  issue_type,
        }


def _extract_plain_text(adf: dict) -> str:
    """
    Recursively flatten Atlassian Document Format (ADF) JSON to plain text.
    ADF is what Jira Cloud returns for description fields.
    """
    if not adf:
        return ""
    node_type = adf.get("type", "")
    content   = adf.get("content", [])
    text      = adf.get("text", "")

    if text:
        return text

    parts = []
    for child in content:
        child_text = _extract_plain_text(child)
        if child_text:
            parts.append(child_text)

    separator = "\n" if node_type in ("paragraph", "bulletList", "orderedList", "listItem", "heading") else ""
    return separator.join(parts)
