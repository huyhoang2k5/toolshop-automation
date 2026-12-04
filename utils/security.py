from typing import Any


class SecretStr(str):
    """String subclass whose repr is masked to prevent secret leaks in tracebacks."""

    def __repr__(self) -> str:
        return "'***REDACTED***'"


class RedactedDict(dict):
    """Dict subclass whose repr masks sensitive authentication and credential keys."""

    _SENSITIVE_KEYS = frozenset({
        'password',
        'password_hash',
        'access_token',
        'token',
        'authorization',
        'cookie',
        'cookies',
        'secret',
    })

    @classmethod
    def redact(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {
                k: (
                    '***REDACTED***'
                    if str(k).lower() in cls._SENSITIVE_KEYS
                    else cls.redact(v)
                )
                for k, v in value.items()
            }
        if isinstance(value, list):
            return [cls.redact(item) for item in value]
        return value

    def __repr__(self) -> str:
        return repr(self.redact(dict(self)))
