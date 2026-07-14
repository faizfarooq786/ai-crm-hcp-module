from typing import Optional

from sqlalchemy.orm import Session

from . import models


# ---------------- HCPs ----------------

def search_hcps(db: Session, query: str = "", limit: int = 20):
    q = db.query(models.HCP)
    if query:
        q = q.filter(models.HCP.name.ilike(f"%{query}%"))
    return q.order_by(models.HCP.name).limit(limit).all()


def get_or_create_hcp(db: Session, name: str) -> models.HCP:
    hcp = db.query(models.HCP).filter(models.HCP.name.ilike(name)).first()
    if not hcp:
        hcp = models.HCP(name=name)
        db.add(hcp)
        db.commit()
        db.refresh(hcp)
    return hcp


# ---------------- Interactions ----------------

def create_interaction(db: Session, data: dict) -> models.Interaction:
    hcp = get_or_create_hcp(db, data.get("hcp_name", "Unknown HCP"))
    interaction = models.Interaction(hcp_id=hcp.id, **data)
    db.add(interaction)
    db.commit()
    db.refresh(interaction)
    return interaction


def get_interaction(db: Session, interaction_id: int) -> Optional[models.Interaction]:
    return db.query(models.Interaction).get(interaction_id)


def get_latest_interaction(db: Session, hcp_name: str = "") -> Optional[models.Interaction]:
    q = db.query(models.Interaction)
    if hcp_name:
        q = q.filter(models.Interaction.hcp_name.ilike(f"%{hcp_name}%"))
    return q.order_by(models.Interaction.id.desc()).first()


def list_interactions(db: Session, hcp_name: str = "", limit: int = 50):
    q = db.query(models.Interaction)
    if hcp_name:
        q = q.filter(models.Interaction.hcp_name.ilike(f"%{hcp_name}%"))
    return q.order_by(models.Interaction.id.desc()).limit(limit).all()


def update_interaction(db: Session, interaction_id: int, updates: dict) -> Optional[models.Interaction]:
    interaction = get_interaction(db, interaction_id)
    if not interaction:
        return None
    allowed = {
        "hcp_name", "interaction_type", "date", "time", "attendees", "topics",
        "materials_shared", "samples_distributed", "sentiment", "outcomes",
        "follow_up_actions",
    }
    for key, value in updates.items():
        if key in allowed and value is not None:
            setattr(interaction, key, value)
    db.commit()
    db.refresh(interaction)
    return interaction


# ---------------- Follow-ups ----------------

def create_follow_up(db: Session, hcp_name: str, due_date: str, note: str,
                     interaction_id: Optional[int] = None) -> models.FollowUp:
    follow_up = models.FollowUp(
        hcp_name=hcp_name, due_date=due_date, note=note, interaction_id=interaction_id,
    )
    db.add(follow_up)
    db.commit()
    db.refresh(follow_up)
    return follow_up


def list_follow_ups(db: Session, limit: int = 50):
    return db.query(models.FollowUp).order_by(models.FollowUp.id.desc()).limit(limit).all()
