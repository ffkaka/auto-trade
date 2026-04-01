"""KIS Open API WebSocket 접속키 관리."""

import requests

from .token_manager import TokenManager


class WebSocketKeyManager:
    """WebSocket 실시간 연결에 필요한 접속키를 발급한다."""

    APPROVAL_PATH = "/oauth2/Approval"

    def __init__(self, token_manager: TokenManager):
        self._tm = token_manager
        self._ws_key: str | None = None

    def get_key(self) -> str:
        """WebSocket 접속키를 발급하거나 캐시된 값을 반환한다."""
        if self._ws_key is None:
            self._ws_key = self._issue_key()
        return self._ws_key

    def invalidate(self) -> None:
        """캐시된 접속키를 무효화한다 (재연결 시 호출)."""
        self._ws_key = None

    def _issue_key(self) -> str:
        url = self._tm.base_url + self.APPROVAL_PATH
        payload = {
            "grant_type": "client_credentials",
            "appkey": self._tm.app_key,
            "secretkey": self._tm.app_secret,
        }
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        if "approval_key" not in data:
            raise RuntimeError(f"WebSocket 접속키 발급 실패: {data}")

        return data["approval_key"]
