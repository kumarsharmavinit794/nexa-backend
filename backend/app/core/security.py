import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext
from passlib.exc import UnknownHashError

from app.core.config import settings
from app.schemas.auth_schema import PasswordResetTokenPayload, TokenPayload


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_BCRYPT_MAX_PASSWORD_LENGTH = 72


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password[:_BCRYPT_MAX_PASSWORD_LENGTH])


def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not hashed_password:
        return False

    try:
        return pwd_context.verify(
            plain_password[:_BCRYPT_MAX_PASSWORD_LENGTH],
            hashed_password,
        )
    except (ValueError, UnknownHashError):
        return False


def _encode_token(
    data: dict[str, Any],
    token_type: str,
    expires_delta: timedelta,
) -> str:
    now = datetime.now(UTC)
    expire = now + expires_delta
    to_encode = data.copy()
    to_encode.update(
        {
            "exp": expire,
            "iat": now,
            "token_type": token_type,
        }
    )

    return jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    return _encode_token(
        data=data,
        token_type="access",
        expires_delta=expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )


def create_refresh_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    return _encode_token(
        data=data,
        token_type="refresh",
        expires_delta=expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )


def create_password_reset_token(
    subject: str,
    expires_delta: timedelta | None = None,
) -> tuple[str, datetime, str]:
    token_jti = secrets.token_urlsafe(32)
    reset_expiry = expires_delta or timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES)
    token = _encode_token(
        data={"sub": subject, "jti": token_jti},
        token_type="password_reset",
        expires_delta=reset_expiry,
    )

    return token, datetime.now(UTC) + reset_expiry, token_jti


def _decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except ExpiredSignatureError as exc:
        raise ValueError("Token has expired.") from exc
    except JWTError as exc:
        raise ValueError("Invalid token.") from exc


def decode_access_token(token: str) -> TokenPayload:
    payload = _decode_token(token)
    token_payload = TokenPayload.model_validate(payload)
    if token_payload.sub is None:
        raise ValueError("Token subject is missing.")
    if token_payload.token_type not in {None, "access"}:
        raise ValueError("Unsupported token type.")

    return token_payload


def decode_refresh_token(token: str) -> TokenPayload:
    payload = _decode_token(token)
    token_payload = TokenPayload.model_validate(payload)
    if token_payload.sub is None:
        raise ValueError("Token subject is missing.")
    if token_payload.token_type != "refresh":
        raise ValueError("Unsupported token type.")

    return token_payload


def decode_password_reset_token(token: str) -> PasswordResetTokenPayload:
    payload = _decode_token(token)
    token_payload = PasswordResetTokenPayload.model_validate(payload)
    if token_payload.sub is None:
        raise ValueError("Reset token subject is missing.")
    if token_payload.jti is None:
        raise ValueError("Reset token identifier is missing.")
    if token_payload.token_type != "password_reset":
        raise ValueError("Unsupported token type.")

    return token_payload
