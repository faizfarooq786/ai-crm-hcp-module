from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class HCP(Base):
    """Healthcare Professional master record."""

    __tablename__ = "hcps"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    specialty = Column(String(200), default="")
    hospital = Column(String(255), default="")
    city = Column(String(120), default="")

    interactions = relationship("Interaction", back_populates="hcp")


class Interaction(Base):
    """A single logged interaction between a field rep and an HCP."""

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(Integer, ForeignKey("hcps.id"), nullable=True)
    hcp_name = Column(String(200), nullable=False, index=True)
    interaction_type = Column(String(50), default="Meeting")  # Meeting / Call / Email / Conference
    date = Column(String(20), default="")   # ISO date string YYYY-MM-DD
    time = Column(String(20), default="")   # HH:MM
    attendees = Column(Text, default="")
    topics = Column(Text, default="")
    materials_shared = Column(Text, default="")      # comma-separated
    samples_distributed = Column(Text, default="")   # comma-separated
    sentiment = Column(String(20), default="Neutral")  # Positive / Neutral / Negative
    outcomes = Column(Text, default="")
    follow_up_actions = Column(Text, default="")
    raw_summary = Column(Text, default="")  # original free-text the rep typed in chat
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class FollowUp(Base):
    """A scheduled follow-up task created by the agent or the rep."""

    __tablename__ = "follow_ups"

    id = Column(Integer, primary_key=True, index=True)
    interaction_id = Column(Integer, ForeignKey("interactions.id"), nullable=True)
    hcp_name = Column(String(200), nullable=False)
    due_date = Column(String(20), default="")
    note = Column(Text, default="")
    status = Column(String(20), default="Pending")  # Pending / Done
    created_at = Column(DateTime, default=utcnow)
