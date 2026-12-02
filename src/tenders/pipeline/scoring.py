"""Score a tender for a profile with the explainable match model and store the result.

The model is rule-based and cheap, so it is recomputed on every run: scores never go
stale when the deadline approaches, the tender changes or the profile is edited.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from tenders.db import repo
from tenders.db.tables import ScoreRow
from tenders.matching import match
from tenders.models import CompanyProfile, Tender
from tenders.profiles import profile_hash


def evaluate_tender(
    session: Session,
    tender: Tender,
    profile: CompanyProfile,
    now: datetime,
    load_chunks,
) -> ScoreRow:
    result = match(tender, profile, load_chunks(tender), now)
    return repo.save_match(
        session,
        tender_id=tender.id,
        profile_id=profile.id,
        profile_hash=profile_hash(profile),
        result=result,
    )
