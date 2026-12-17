"""Communication with Home Assistant Core and Supervisor."""
from __future__ import annotations

import json
import os
import threading
from typing import Any

import requests
import websocket

from i18n import tr


class SupervisorError(RuntimeError):
    """Raised when a Supervisor or Core API operation fails."""

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.template = message
        self.fields: dict[str, str] = {}

    @classmethod
    def translated(cls, template: str, *, code: str | None = None, **fields: Any) -> SupervisorError:
        """Keep the original template for update checks shared between sessions."""
        error = cls(tr(template, **fields), code=code)
        error.template = template
        error.fields = {name: str(value) for name, value in fields.items()}
        return error


class HomeAssistantClient:
    """Small synchronous client for the internal Supervisor proxies."""

    def __init__(self, token: str | None = None, timeout: int = 30) -> None:
        self.token = token or os.environ.get("SUPERVISOR_TOKEN", "")
        self.timeout = timeout
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return bool(self.token)

    def _headers(self) -> dict[str, str]:
        if not self.token:
            raise SupervisorError.translated("SUPERVISOR_TOKEN ist nicht verfügbar.")
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        timeout: int | None = None,
    ) -> Any:
        if not path.startswith("/"):
            path = f"/{path}"
        try:
            response = requests.request(
                method,
                f"http://supervisor{path}",
                headers=self._headers(),
                json=payload,
                timeout=timeout or self.timeout,
            )
        except requests.RequestException as exc:
            raise SupervisorError.translated("Supervisor ist nicht erreichbar: {exc}", exc=exc) from exc

        try:
            body = response.json()
        except ValueError:
            body = None

        if response.status_code >= 300:
            detail = ""
            if isinstance(body, dict):
                detail = str(body.get("message") or body.get("error") or "")
            if not detail:
                detail = response.text[:500]
            raise SupervisorError.translated(
                "Supervisor-Anfrage wurde abgelehnt ({status}): {detail}",
                status=response.status_code, detail=detail,
            )

        if isinstance(body, dict) and body.get("result") == "error":
            if body.get("message"):
                raise SupervisorError(str(body["message"]))
            raise SupervisorError.translated("Supervisor-Anfrage fehlgeschlagen.")
        if isinstance(body, dict) and "data" in body:
            return body.get("data")
        return body if body is not None else {"result": "ok"}

    def restart_core(self) -> Any:
        """Restart Home Assistant Core through Supervisor."""
        return self._request("POST", "/core/restart", payload={})

    def reload_store(self) -> Any:
        """Refresh app repositories and available versions."""
        return self._request("POST", "/store/reload", payload={}, timeout=120)

    def get_self_info(self) -> dict[str, Any]:
        """Return Supervisor metadata for the calling app."""
        result = self._request("GET", "/addons/self/info")
        if not isinstance(result, dict):
            raise SupervisorError.translated("Supervisor lieferte keine gültigen App-Informationen.")
        return result

    def websocket_command(self, command: dict[str, Any]) -> Any:
        """Execute one Home Assistant WebSocket command."""
        if not self.token:
            raise SupervisorError.translated("SUPERVISOR_TOKEN ist nicht verfügbar.")

        with self._lock:
            ws = None
            try:
                ws = websocket.create_connection(
                    "ws://supervisor/core/websocket",
                    timeout=self.timeout,
                    header=[f"Authorization: Bearer {self.token}"],
                )
                hello = json.loads(ws.recv())
                if hello.get("type") != "auth_required":
                    raise SupervisorError.translated("Unerwartete WebSocket-Antwort: {reply}", reply=hello)

                ws.send(json.dumps({"type": "auth", "access_token": self.token}))
                auth = json.loads(ws.recv())
                if auth.get("type") != "auth_ok":
                    raise SupervisorError.translated(
                        "Home-Assistant-Authentifizierung fehlgeschlagen: {auth}", auth=auth
                    )

                message = {"id": 1, **command}
                ws.send(json.dumps(message))
                while True:
                    result = json.loads(ws.recv())
                    if result.get("id") != 1:
                        continue
                    if result.get("type") != "result":
                        raise SupervisorError.translated("Unerwartete WebSocket-Antwort: {reply}", reply=result)
                    if not result.get("success", False):
                        error = result.get("error") or {}
                        detail = error.get("message") or error.get("code")
                        if detail:
                            raise SupervisorError(str(detail), code=error.get("code"))
                        raise SupervisorError.translated("WebSocket-Befehl fehlgeschlagen.")
                    return result.get("result")
            except (OSError, websocket.WebSocketException, json.JSONDecodeError) as exc:
                raise SupervisorError.translated("Home-Assistant-WebSocket nicht erreichbar: {exc}", exc=exc) from exc
            finally:
                if ws is not None:
                    try:
                        ws.close()
                    except Exception:
                        pass

    def list_extension_repositories(self) -> tuple[str, list[dict[str, Any]]]:
        """Prefer Core's Marketplace. Only older installations need the HACS command."""
        try:
            result = self.websocket_command({"type": "marketplace/repositories/list"})
        except SupervisorError as exc:
            if exc.code != "unknown_command":
                raise
            return "hacs", self.list_hacs_repositories()
        if not isinstance(result, list):
            raise SupervisorError.translated("Der Marketplace lieferte keine Repository-Liste.")
        return "marketplace", [item for item in result if isinstance(item, dict)]

    def list_hacs_repositories(self) -> list[dict[str, Any]]:
        result = self.websocket_command({"type": "hacs/repositories/list"})
        if not isinstance(result, list):
            raise SupervisorError.translated("HACS lieferte keine Repository-Liste.")
        return [item for item in result if isinstance(item, dict)]

    def get_lovelace_info(self) -> dict[str, Any]:
        """Get resource mode when supported; older Core releases may omit this call."""
        result = self.websocket_command({"type": "lovelace/info"})
        return result if isinstance(result, dict) else {}

    def list_dashboard_resources(self) -> list[dict[str, Any]]:
        """List UI-managed Lovelace resource entries using Core's WebSocket API."""
        result = self.websocket_command({"type": "lovelace/resources"})
        if isinstance(result, dict):
            result = result.get("resources")
        if not isinstance(result, list):
            raise SupervisorError.translated("Home Assistant meldet keine gültige Ressourcenliste.")
        return [r for r in result if isinstance(r, dict)]

    def create_dashboard_resource(self, url: str, resource_type: str) -> dict[str, Any]:
        result = self.websocket_command({
            "type": "lovelace/resources/create",
            "url": url,
            "res_type": resource_type,
        })
        return result if isinstance(result, dict) else {}

    def update_dashboard_resource(
        self, resource_id: str, url: str, resource_type: str
    ) -> dict[str, Any]:
        result = self.websocket_command({
            "type": "lovelace/resources/update",
            "resource_id": resource_id,
            "url": url,
            "res_type": resource_type,
        })
        return result if isinstance(result, dict) else {}

    def delete_dashboard_resource(self, resource_id: str) -> None:
        self.websocket_command({
            "type": "lovelace/resources/delete",
            "resource_id": resource_id,
        })

    def remove_hacs_repository(self, repository_id: str) -> None:
        self.websocket_command(
            {"type": "hacs/repository/remove", "repository": str(repository_id)}
        )

    def uninstall_marketplace_repository(self, repository_id: str) -> None:
        """Let Core check whether the repository is still in use."""
        self.websocket_command(
            {"type": "marketplace/repository/uninstall", "repository": str(repository_id)}
        )
