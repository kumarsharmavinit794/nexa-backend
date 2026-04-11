from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.db.models.password_reset_token import PasswordResetToken
from app.db.models.user import User
from app.schemas.user_schema import UserCreate


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user_in: UserCreate, hashed_password: str) -> User:
    db_user = User(
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=hashed_password,
        role=user_in.role,
        gender=user_in.gender,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def list_users(db: Session) -> list[User]:
    return db.query(User).order_by(User.created_at.desc()).all()


def create_password_reset_token_record(
    db: Session,
    user_id: int,
    token_jti: str,
    expires_at: datetime,
) -> PasswordResetToken:
    now = datetime.now(UTC)
    active_tokens = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .all()
    )
    for active_token in active_tokens:
        active_token.used_at = now

    reset_token = PasswordResetToken(
        user_id=user_id,
        token_jti=token_jti,
        expires_at=expires_at,
    )
    db.add(reset_token)
    db.commit()
    db.refresh(reset_token)
    return reset_token


def get_active_password_reset_token(
    db: Session,
    user_id: int,
    token_jti: str,
) -> PasswordResetToken | None:
    now = datetime.now(UTC)
    return (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.token_jti == token_jti,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .first()
    )


def list_active_password_reset_tokens(db: Session, user_id: int) -> list[PasswordResetToken]:
    now = datetime.now(UTC)
    return (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .all()
    )
