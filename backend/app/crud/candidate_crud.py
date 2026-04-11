from sqlalchemy.orm import Session

from app.db.models.candidate import Candidate
from app.schemas.candidate_schema import CandidateCreate


def create_candidate(db: Session, candidate_in: CandidateCreate, profile_score: float) -> Candidate:
    candidate = Candidate(**candidate_in.model_dump(), profile_score=profile_score)
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate


def get_candidate(db: Session, candidate_id: int) -> Candidate | None:
    return db.query(Candidate).filter(Candidate.id == candidate_id).first()


def list_candidates(db: Session) -> list[Candidate]:
    return db.query(Candidate).order_by(Candidate.created_at.desc()).all()
