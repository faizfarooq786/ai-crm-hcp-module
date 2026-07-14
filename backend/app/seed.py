"""Seed a few HCP profiles so search/autocomplete has data on first run."""
from sqlalchemy.orm import Session

from . import models

SEED_HCPS = [
    {"name": "Dr. Smith", "specialty": "Cardiology", "hospital": "City General Hospital", "city": "Mumbai"},
    {"name": "Dr. Sharma", "specialty": "Endocrinology", "hospital": "Apollo Hospital", "city": "Delhi"},
    {"name": "Dr. Patel", "specialty": "Oncology", "hospital": "Tata Memorial", "city": "Mumbai"},
    {"name": "Dr. Gupta", "specialty": "Neurology", "hospital": "Fortis Healthcare", "city": "Bengaluru"},
    {"name": "Dr. Khan", "specialty": "General Medicine", "hospital": "Max Super Speciality", "city": "Hyderabad"},
]


def seed_hcps(db: Session):
    if db.query(models.HCP).count() == 0:
        for row in SEED_HCPS:
            db.add(models.HCP(**row))
        db.commit()
