import pytest

REQUIRED: dict[str, str] = {
    "OIDC_ISSUER": "https://sso.example.com/realms/example",
    "OIDC_JWKS_URL": "https://sso.example.com/realms/example/certs",
    "SLACK_BOT_TOKEN": "xoxb-test",
    "SLACK_DEFAULT_TARGET": "#homelab",
    "SLACK_ALLOWED_TARGETS": "#homelab,#alerts",
    "SMTP_HOST": "smtp.example.com",
    "SMTP_USERNAME": "notifications",
    "SMTP_PASSWORD": "<password>",
    "SMTP_SENDER": "notifications@example.com",
    "EMAIL_DEFAULT_TARGET": "you@example.com",
    "EMAIL_ALLOWED_TARGETS": "you@example.com,@example.com",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "",
}

DEFAULTED: tuple[str, ...] = (
    "APP_ENV",
    "CONFIGURATION_DIR",
    "DEPLOYMENT_ENVIRONMENT",
    "LOG_LEVEL",
    "WEB_BASE_PATH",
    "APP_ROOT_PATH",
    "OIDC_AUDIENCE",
    "APP_REQUIRED_ROLE",
    "WEB_DOCS",
    "DELIVERY_WORKERS",
    "DELIVERY_ATTEMPTS",
    "DELIVERY_RETRY_DELAY",
    "DELIVERY_LEASE_SECONDS",
    "SLACK_API_URL",
    "SLACK_TIMEOUT_SECONDS",
    "SMTP_PORT",
    "SMTP_SECURITY",
    "SMTP_TIMEOUT_SECONDS",
)


def apply_test_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in DEFAULTED:
        monkeypatch.delenv(key, raising=False)
    for key, value in REQUIRED.items():
        monkeypatch.setenv(key, value)
