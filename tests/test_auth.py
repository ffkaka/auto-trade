"""인증 모듈 테스트."""

from unittest.mock import MagicMock, patch


def test_token_manager_refresh():
    """토큰 발급 성공 시 token이 설정된다."""
    with (
        patch("auth.token_manager.requests.post") as mock_post,
        patch("auth.token_manager._load_env"),
        patch("auth.token_manager._load_config", return_value={
            "kis": {"virtual": True, "virtual_url": "https://test.url", "real_url": ""}
        }),
        patch.dict("os.environ", {"APP_KEY": "test_key", "APP_SECRET": "test_secret"}),
    ):
        mock_post.return_value.json.return_value = {
            "access_token": "mock_token_123",
            "expires_in": 86400,
        }
        mock_post.return_value.raise_for_status = MagicMock()

        from auth.token_manager import TokenManager
        tm = TokenManager()
        token = tm.get_token()

        assert token == "mock_token_123"
        assert not tm._is_expired()


def test_token_manager_is_expired_initially():
    """초기 상태에서는 만료된 것으로 간주한다."""
    with (
        patch("auth.token_manager._load_env"),
        patch("auth.token_manager._load_config", return_value={
            "kis": {"virtual": True, "virtual_url": "https://test.url", "real_url": ""}
        }),
        patch.dict("os.environ", {"APP_KEY": "k", "APP_SECRET": "s"}),
    ):
        from auth.token_manager import TokenManager
        tm = TokenManager()
        assert tm._is_expired()
