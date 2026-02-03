"""
pain_detector/extractor.py
Pain extraction using Claude API.
"""
import json
import time
from typing import Optional
import anthropic
from .models import FilteredSignal, PainPoint
from .config import settings


EXTRACTION_PROMPT = """Extract the pain point from this text. Return ONLY valid JSON, no other text.

{
  "valid": true/false,
  "who": "specific role experiencing this pain",
  "context": "situation when pain occurs",
  "problem": "the specific problem in one sentence",
  "current_solution": "how they solve it now, or 'none'",
  "intensity": "high/medium/low"
}

Rules:
- If no clear pain point exists, return {"valid": false}
- "who" must be a specific role (e.g., "SaaS founders", "DevOps engineers"), not "people" or "users"
- "problem" must be specific and actionable, not vague
- "intensity": high = explicit frustration, medium = inconvenience, low = minor annoyance

Text:
{text}"""


def get_client() -> anthropic.Anthropic:
    """Get Anthropic client."""
    return anthropic.Anthropic(api_key=settings.anthropic_api_key)


def extract_pain(signal: FilteredSignal) -> PainPoint:
    """
    Extract structured pain point from a signal using Claude.
    
    Args:
        signal: FilteredSignal to process
        
    Returns:
        PainPoint (may have valid=False if no clear pain)
    """
    client = get_client()
    
    # Truncate very long texts
    text = signal.text[:2000] if len(signal.text) > 2000 else signal.text
    
    try:
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            messages=[{
                "role": "user",
                "content": EXTRACTION_PROMPT.format(text=text)
            }]
        )
        
        # Parse JSON from response
        response_text = response.content[0].text.strip()
        
        # Handle potential markdown code blocks
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
            response_text = response_text.strip()
        
        data = json.loads(response_text)
        
        if not data.get("valid", False):
            return PainPoint(
                id=f"pain_{signal.id}",
                who="",
                context="",
                problem="",
                current_solution="",
                intensity="low",
                source_id=signal.id,
                source_url=signal.url,
                source_text=signal.text[:500],
                valid=False
            )
        
        return PainPoint(
            id=f"pain_{signal.id}",
            who=data.get("who", "Unknown"),
            context=data.get("context", ""),
            problem=data.get("problem", ""),
            current_solution=data.get("current_solution", "none"),
            intensity=data.get("intensity", "medium"),
            source_id=signal.id,
            source_url=signal.url,
            source_text=signal.text[:500],
            valid=True
        )
        
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        return PainPoint(
            id=f"pain_{signal.id}",
            who="",
            context="",
            problem="",
            current_solution="",
            intensity="low",
            source_id=signal.id,
            source_url=signal.url,
            source_text=signal.text[:500],
            valid=False
        )
    except anthropic.APIError as e:
        print(f"API error for signal {signal.id}: {e}")
        return PainPoint(
            id=f"pain_{signal.id}",
            who="",
            context="",
            problem="",
            current_solution="",
            intensity="low",
            source_id=signal.id,
            source_url=signal.url,
            source_text=signal.text[:500],
            valid=False
        )


def extract_batch(
    signals: list[FilteredSignal], 
    delay: float = 0.5
) -> list[PainPoint]:
    """
    Extract pain points from multiple signals with rate limiting.
    
    Args:
        signals: List of FilteredSignal to process
        delay: Seconds to wait between API calls
        
    Returns:
        List of PainPoint
    """
    results = []
    
    for signal in signals:
        pain = extract_pain(signal)
        results.append(pain)
        
        if delay > 0:
            time.sleep(delay)
    
    return results
