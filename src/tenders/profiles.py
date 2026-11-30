"""Company profiles from YAML files; profile id = file name without extension."""

import hashlib
import json
from pathlib import Path

import yaml

from tenders.models import CompanyProfile

# files that document the format and must not be loaded as real profiles
TEMPLATE_FILES = {"example.yaml"}


def load_profile(path: Path) -> CompanyProfile:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("id", path.stem)
    return CompanyProfile.model_validate(data)


def load_profiles(directory: Path) -> list[CompanyProfile]:
    return [
        load_profile(path)
        for path in sorted(Path(directory).glob("*.yaml"))
        if path.name not in TEMPLATE_FILES
    ]


def profile_hash(profile: CompanyProfile) -> str:
    """Stable hash of everything that affects filtering and scoring."""
    payload = json.dumps(profile.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()
