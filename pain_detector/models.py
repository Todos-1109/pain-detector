"""
pain_detector/models.py
Pydantic models for data structures.
"""
from pydantic import BaseModel
from typing import Optional


class RawSignal(BaseModel):
    """Raw signal from Reddit (post or comment)."""
    id: str
    title: str
    text: str
    url: str
    score: int
    created_utc: float
    subreddit: str
    signal_type: str = "post"  # "post" or "comment"


class FilteredSignal(BaseModel):
    """Signal that passed pain marker filtering."""
    id: str
    text: str  # Combined title + text
    url: str
    subreddit: str
    pain_markers: list[str]
    marker_count: int


class PainPoint(BaseModel):
    """Extracted structured pain point."""
    id: str
    who: str
    context: str
    problem: str
    current_solution: str
    intensity: str  # "high", "medium", "low"
    source_id: str
    source_url: str
    source_text: str
    valid: bool = True


class PainCluster(BaseModel):
    """Cluster of similar pain points."""
    id: str
    representative: PainPoint
    members: list[PainPoint]
    frequency: int
