"""
pain_detector/filter.py
Pain marker filtering.
"""
import re
from typing import Optional
from .models import RawSignal, FilteredSignal


PAIN_MARKERS = [
    # Frustration indicators
    r"\bfrustrat",
    r"\bhate when\b",
    r"\bannoy",
    r"\bdrives me crazy\b",
    r"\bsick of\b",
    r"\btired of\b",
    r"\bpain point",
    r"\bstruggl",
    
    # Unmet needs
    r"\bwish there was\b",
    r"\blooking for\b",
    r"\banyone know\b",
    r"\bis there a tool\b",
    r"\brecommendations?\b",
    r"\balternative to\b",
    r"\bneed help\b",
    r"\bany suggestions?\b",
    
    # Time/money waste
    r"\bwaste time\b",
    r"\btakes forever\b",
    r"\btoo expensive\b",
    r"\bhours every\b",
    r"\bmanual process\b",
    r"\bmanually\b",
    r"\btedious\b",
    r"\btime.?consuming\b",
    
    # Broken solutions
    r"\bdoesn't work\b",
    r"\bdoesnt work\b",
    r"\bbroken\b",
    r"\bbuggy\b",
    r"\bswitching from\b",
    r"\bgave up on\b",
    r"\bstopped using\b",
]


def has_pain_markers(text: str, min_markers: int = 1) -> tuple[bool, list[str]]:
    """
    Check if text contains pain markers.
    
    Args:
        text: Text to check
        min_markers: Minimum markers required
        
    Returns:
        Tuple of (has_markers, list_of_found_markers)
    """
    text_lower = text.lower()
    found_markers = []
    
    for pattern in PAIN_MARKERS:
        if re.search(pattern, text_lower):
            found_markers.append(pattern)
    
    return len(found_markers) >= min_markers, found_markers


def filter_signals(
    signals: list[RawSignal], 
    min_markers: int = 1,
    min_text_length: int = 50
) -> list[FilteredSignal]:
    """
    Filter signals by pain markers.
    
    Args:
        signals: List of RawSignal to filter
        min_markers: Minimum pain markers required
        min_text_length: Minimum combined text length
        
    Returns:
        List of FilteredSignal that passed filtering
    """
    filtered = []
    
    for signal in signals:
        # Combine title and text
        combined_text = f"{signal.title} {signal.text}".strip()
        
        # Skip too short signals
        if len(combined_text) < min_text_length:
            continue
        
        has_markers, markers = has_pain_markers(combined_text, min_markers)
        
        if has_markers:
            filtered.append(FilteredSignal(
                id=signal.id,
                text=combined_text,
                url=signal.url,
                subreddit=signal.subreddit,
                pain_markers=markers,
                marker_count=len(markers)
            ))
    
    return filtered
