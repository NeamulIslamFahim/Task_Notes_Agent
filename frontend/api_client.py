from __future__ import annotations

import os
from typing import Any

import requests

from backend.core.config import settings


class APIClientError(Exception):
    """Raised when communication with the FastAPI backend fails."""


class BackendClient:
    def __init__(self, base_url: str | None = None, timeout: float = 30.0) -> None:
        env_url = os.getenv("API_BASE_URL")
        default_url = f"http://{settings.API_HOST}:{settings.API_PORT}"
        self.base_url = (base_url or env_url or default_url).rstrip("/")
        self.timeout = timeout

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/")

    def get_tasks(self) -> list[dict[str, Any]]:
        data = self._request("GET", "/tasks")
        tasks = data.get("tasks", [])
        return tasks if isinstance(tasks, list) else []

    def send_message(self, message: str) -> dict[str, Any]:
        return self._request("POST", "/chat", json={"message": message})

    def _request(
        self,
        method: str,
        path: str,
        json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = requests.request(
                method=method,
                url=url,
                json=json,
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise APIClientError("Unexpected response format from backend.")
            return payload
        except requests.ConnectionError as exc:
            raise APIClientError(
                f"Cannot connect to backend at {self.base_url}. Is Uvicorn running?"
            ) from exc
        except requests.Timeout as exc:
            raise APIClientError("Backend request timed out.") from exc
        except requests.HTTPError as exc:
            detail = ""
            if exc.response is not None:
                try:
                    body = exc.response.json()
                    detail = str(body.get("detail") or body)
                except ValueError:
                    detail = exc.response.text
            raise APIClientError(
                f"API error ({exc.response.status_code if exc.response else 'unknown'}): {detail}"
            ) from exc
        except ValueError as exc:
            raise APIClientError("Invalid JSON returned by backend.") from exc