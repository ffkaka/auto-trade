"""KIS Open API 공통 HTTP 클라이언트 (Rate Limiter 포함)."""

import os
import threading
import time

import requests
import yaml
from dotenv import load_dotenv

from auth.token_manager import TokenManager


def _load_config() -> dict:
    config_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.yaml")
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


class _TokenBucketRateLimiter:
    """토큰 버킷 방식 Rate Limiter."""

    def __init__(self, rate: float):
        self._rate = rate          # 초당 허용 요청 수
        self._tokens = rate
        self._last_check = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_check
            self._last_check = now
            self._tokens = min(self._rate, self._tokens + elapsed * self._rate)
            if self._tokens < 1:
                sleep_time = (1 - self._tokens) / self._rate
                time.sleep(sleep_time)
                self._tokens = 0
            else:
                self._tokens -= 1


class BaseClient:
    """KIS API 공통 헤더, Rate Limit, 오류 처리를 담당하는 HTTP 클라이언트."""

    def __init__(self, token_manager: TokenManager):
        self._tm = token_manager
        config = _load_config()

        env_path = os.path.join(os.path.dirname(__file__), "..", "config", ".env")
        load_dotenv(env_path)
        self._account_no = os.environ["ACCOUNT_NO"]

        rate = config["kis"]["rate_limit_per_second"]
        self._limiter = _TokenBucketRateLimiter(rate)
        self._session = requests.Session()

    @property
    def account_no(self) -> str:
        return self._account_no

    @property
    def base_url(self) -> str:
        return self._tm.base_url

    def _headers(self, tr_id: str, extra: dict | None = None) -> dict:
        headers = {
            "Content-Type": "application/json",
            "authorization": f"Bearer {self._tm.get_token()}",
            "appkey": self._tm.app_key,
            "appsecret": self._tm.app_secret,
            "tr_id": tr_id,
        }
        if extra:
            headers.update(extra)
        return headers

    def get(self, path: str, tr_id: str, params: dict | None = None) -> dict:
        self._limiter.acquire()
        url = self.base_url + path
        resp = self._session.get(url, headers=self._headers(tr_id), params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        self._check_response(data)
        return data

    def post(self, path: str, tr_id: str, payload: dict | None = None) -> dict:
        self._limiter.acquire()
        url = self.base_url + path
        resp = self._session.post(
            url, headers=self._headers(tr_id), json=payload or {}, timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        self._check_response(data)
        return data

    @staticmethod
    def _check_response(data: dict) -> None:
        rt_cd = data.get("rt_cd", "0")
        if rt_cd != "0":
            msg = data.get("msg1", "Unknown error")
            raise RuntimeError(f"KIS API 오류 [{rt_cd}]: {msg}")
