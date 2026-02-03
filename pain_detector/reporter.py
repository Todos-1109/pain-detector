"""
pain_detector/reporter.py
Markdown report generation.
"""
from datetime import datetime
from typing import Optional
from .models import PainCluster


def generate_report(
    clusters: list[PainCluster],
    stats: dict,
    subreddit: Optional[str] = None
) -> str:
    """
    Generate Markdown report from clusters.
    
    Args:
        clusters: List of PainCluster (already sorted by frequency)
        stats: Dictionary with signals_analyzed, filtered, pains_found
        subreddit: Subreddit name for title
        
    Returns:
        Markdown string
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    title = f"r/{subreddit}" if subreddit else "Pain Points"
    
    lines = [
        f"# Pain Points Report: {title}",
        "",
        f"**Generated:** {now}",
        f"**Signals analyzed:** {stats.get('signals_analyzed', 'N/A')}",
        f"**With pain markers:** {stats.get('filtered', 'N/A')}",
        f"**Pain points found:** {stats.get('pains_found', 'N/A')}",
        f"**Clusters:** {len(clusters)}",
        "",
        "---",
        "",
    ]
    
    for i, cluster in enumerate(clusters, 1):
        pain = cluster.representative
        
        lines.extend([
            f"## #{i}: {pain.problem[:80]}{'...' if len(pain.problem) > 80 else ''}",
            "",
            f"**Frequency:** {cluster.frequency} mentions",
            "",
            f"**Who:** {pain.who}",
            "",
            f"**Context:** {pain.context}",
            "",
            f"**Problem:** {pain.problem}",
            "",
            f"**Current Solution:** {pain.current_solution}",
            "",
            f"**Intensity:** {pain.intensity}",
            "",
            "**Sources:**",
        ])
        
        # Add sources (up to 5)
        seen_urls = set()
        source_count = 0
        for member in cluster.members:
            if member.source_url not in seen_urls and source_count < 5:
                lines.append(f"- [{member.source_url}]({member.source_url})")
                seen_urls.add(member.source_url)
                source_count += 1
        
        lines.extend(["", "---", ""])
    
    return "\n".join(lines)


def format_cluster_preview(cluster: PainCluster, index: int) -> str:
    """
    Format a single cluster for CLI preview.
    
    Args:
        cluster: PainCluster to format
        index: Position number (1-based)
        
    Returns:
        Formatted string
    """
    pain = cluster.representative
    return f"""
#{index} | Frequency: {cluster.frequency}
Who: {pain.who}
Problem: {pain.problem[:100]}{'...' if len(pain.problem) > 100 else ''}
Solution: {pain.current_solution}
""".strip()
