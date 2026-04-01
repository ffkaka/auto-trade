"""KIS Open API OAuth 2.0 액세스 토큰 관리."""

import os
from datetime import datetime, timedelta

import requests
import yaml
from dotenv import load_dotenv


def _load_config() -> dict:
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def _load_env():
    env_path = os.path.join(os.path.dirname(__file__), "..", "config", ".env")
    load_dotenv(env_path)


class TokenManager:
    """KIS REST API 액세스 토큰을 발급하고 만료 시 자동 갱신한다."""

    TOKEN_PATH = "/oauth2/tokenP"
    REVOKE_PATH = "/oauth2/revokeP"

    def __init__(self):
        _load_env()
        config = _load_config()
        self._app_key = os.environ["APP_KEY"]
        self._app_secret = os.environ["APP_SECRET"]
        self._is_virtual: bool = config["kis"]["virtual"]
        self._base_url: str = (
            config["kis"]["virtual_url"] if self._is_virtual else config["kis"]["real_url"]
        )
        self._token: str | None = None
        self._expires_at: datetime | None = None

    @property
    def is_virtual(self) -> bool:
        return self._is_virtual

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def app_key(self) -> str:
        return self._app_key

    @property
    def app_secret(self) -> str:
        return self._app_secret

    def get_token(self) -> str:
        """유효한 액세스 토큰을 반환한다. 만료 시 자동 갱신."""
        if self._is_expired():
            self._refresh_token()
        return self._token  # type: ignore[return-value]

    def _is_expired(self) -> bool:
        if self._token is None or self._expires_at is None:
            return True
        # 만료 5분 전에 갱신
        return datetime.now() >= self._expires_at - timedelta(minutes=5)

    def _refresh_token(self) -> None:
        url = self._base_url + self.TOKEN_PATH
        payload = {
            "grant_type": "client_credentials",
            "appkey": self._app_key,
            "appsecret": self._app_secret,
        }
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        if "access_token" not in data:
            raise RuntimeError(f"토큰 발급 실패: {data}")

        self._token = data["access_token"]
        # KIS는 expires_in(초) 또는 access_token_token_expired 필드를 반환
        expires_in = data.get("expires_in", 86400)
        self._expires_at = datetime.now() + timedelta(seconds=int(expires_in))

    def revoke_token(self) -> None:
        """현재 토큰을 폐기한다."""
        if self._token is None:
            return
        url = self._base_url + self.REVOKE_PATH
        payload = {
            "appkey": self._app_key,
            "appsecret": self._app_secret,
            "token": self._token,
        }
        requests.post(url, json=payload, timeout=10)
        self._token = None
        self._expires_at = None
