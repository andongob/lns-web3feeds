import os
from dataclasses import dataclass


@dataclass(frozen=True)
class SheetsConfig:
    key: str
    name: str
    creds_path: str


@dataclass(frozen=True)
class AppConfig:
    model_name: str
    request_timeout: int
    verify_ssl: bool
    sheets: SheetsConfig

    @classmethod
    def from_runtime(cls, secrets: object | None = None) -> "AppConfig":
        sheet_key = _read_setting(
            "SHEET_KEY",
            secrets,
            "sheets",
            "sheet_key",
            "1krxzIvoV0LtURVHJLxqVHsKLacyOZspc7l_B4NFtAgs",
        )
        sheet_name = _read_setting("SHEET_NAME", secrets, "sheets", "sheet_name", "urls")
        creds_path = _read_setting(
            "GOOGLE_CREDS_PATH",
            secrets,
            "sheets",
            "creds_path",
            "credentials_google_accurate_feeds.json",
        )
        model_name = _read_setting(
            "MODEL_NAME",
            secrets,
            "model",
            "name",
            "all-MiniLM-L6-v2",
        )
        request_timeout = int(_read_setting("REQUEST_TIMEOUT", secrets, "http", "timeout", "8"))
        verify_ssl = _to_bool(_read_setting("VERIFY_SSL", secrets, "http", "verify_ssl", "false"))
        return cls(
            model_name=model_name,
            request_timeout=request_timeout,
            verify_ssl=verify_ssl,
            sheets=SheetsConfig(key=sheet_key, name=sheet_name, creds_path=creds_path),
        )


def _read_setting(
    env_name: str,
    secrets: object | None,
    section: str,
    key: str,
    default: str | None = None,
) -> str:
    value = os.getenv(env_name)
    if value:
        return value

    if secrets is not None:
        try:
            section_value = secrets[section]
            nested_value = section_value.get(key) if hasattr(section_value, "get") else section_value[key]
            if nested_value:
                return str(nested_value)
        except Exception:
            pass

    if default is None:
        raise ValueError(f"Missing required setting: {env_name}")
    return default


def _to_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}
