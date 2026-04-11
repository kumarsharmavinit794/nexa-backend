import logging
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_refresh_token,
    decode_password_reset_token,
    decode_refresh_token,
    get_password_hash,
    verify_password,
)
from app.crud.user_crud import (
    create_password_reset_token_record,
    create_user,
    get_active_password_reset_token,
    get_user_by_email,
    get_user_by_id,
    list_active_password_reset_tokens,
)
from app.db.models.user import User
from app.schemas.auth_schema import Token
from app.schemas.user_schema import UserCreate


logger = logging.getLogger(__name__)
FORGOT_PASSWORD_RESPONSE_MESSAGE = (
    "If an account with that email exists, a password reset link has been sent."
)


def register_user(db: Session, user_in: UserCreate) -> User:
    existing_user = get_user_by_email(db, user_in.email)
    if existing_user is not None:
        raise ValueError("User with this email already exists.")

    return create_user(
        db=db,
        user_in=user_in,
        hashed_password=get_password_hash(user_in.password),
    )


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if user is None:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def login_user(db: Session, email: str, password: str) -> Token | None:
    user = authenticate_user(db, email, password)
    if user is None:
        return None

    token = create_access_token({"sub": user.email})
    refresh_token = create_refresh_token({"sub": user.email})
    return Token(
        access_token=token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def refresh_access_token(db: Session, refresh_token: str) -> Token:
    try:
        payload = decode_refresh_token(refresh_token)
    except ValueError as exc:
        raise ValueError("Invalid or expired refresh token.") from exc

    user = get_user_by_email(db, payload.sub)
    if user is None:
        raise ValueError("Invalid or expired refresh token.")

    access_token = create_access_token({"sub": user.email})
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


def _persist_password_change(db: Session, user: User, new_password: str) -> User:
    now = datetime.now(UTC)
    user.hashed_password = get_password_hash(new_password)

    active_reset_tokens = list_active_password_reset_tokens(db, user.id)
    for reset_token in active_reset_tokens:
        reset_token.used_at = now
        db.add(reset_token)

    db.add(user)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    db.refresh(user)
    return user


def update_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> User:
    if not verify_password(current_password, user.hashed_password):
        raise ValueError("Current password is incorrect.")
    if verify_password(new_password, user.hashed_password):
        raise ValueError("New password must be different from the current password.")

    return _persist_password_change(db, user, new_password)


def _simulate_password_reset_delivery(email: str, token: str) -> None:
    logger.warning("Simulated password reset email for %s. Reset token: %s", email, token)


def request_password_reset(db: Session, email: str) -> str:
    user = get_user_by_email(db, email)
    delivery_mode = "simulated"

    if settings.EMAILS_ENABLED:
        logger.info(
            "EMAILS_ENABLED is set, but no email provider is configured yet. Falling back to simulated delivery."
        )

    if user is None:
        logger.info("Password reset requested for non-existent email: %s", email)
        return delivery_mode

    reset_token, expires_at, token_jti = create_password_reset_token(str(user.id))
    create_password_reset_token_record(
        db=db,
        user_id=user.id,
        token_jti=token_jti,
        expires_at=expires_at,
    )

    _simulate_password_reset_delivery(user.email, reset_token)
    return delivery_mode


def reset_password(db: Session, token: str, new_password: str) -> User:
    try:
        token_payload = decode_password_reset_token(token)
        user_id = int(token_payload.sub)
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid or expired reset token.") from exc

    user = get_user_by_id(db, user_id)
    if user is None:
        raise ValueError("Invalid or expired reset token.")

    reset_token_record = get_active_password_reset_token(
        db=db,
        user_id=user.id,
        token_jti=token_payload.jti,
    )
    if reset_token_record is None:
        raise ValueError("Invalid or expired reset token.")
    if verify_password(new_password, user.hashed_password):
        raise ValueError("New password must be different from the current password.")

    return _persist_password_change(db, user, new_password)
