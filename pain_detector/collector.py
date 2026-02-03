"""
pain_detector/collector.py
Reddit data collection via PRAW.
"""
import praw
from typing import Generator
from .models import RawSignal
from .config import settings


def get_reddit_client() -> praw.Reddit:
    """Create and return Reddit client."""
    return praw.Reddit(
        client_id=settings.reddit_client_id,
        client_secret=settings.reddit_client_secret,
        user_agent=settings.reddit_user_agent
    )


def get_posts(subreddit: str, limit: int = 500) -> list[RawSignal]:
    """
    Collect posts from a subreddit.
    
    Args:
        subreddit: Subreddit name without r/
        limit: Maximum number of posts to collect
        
    Returns:
        List of RawSignal objects
    """
    reddit = get_reddit_client()
    sub = reddit.subreddit(subreddit)
    signals = []
    
    # Collect from hot, new, and top to get diverse signals
    seen_ids = set()
    
    for sort_method in ['hot', 'new', 'top']:
        if len(signals) >= limit:
            break
            
        if sort_method == 'hot':
            posts = sub.hot(limit=limit // 2)
        elif sort_method == 'new':
            posts = sub.new(limit=limit // 3)
        else:
            posts = sub.top(time_filter='month', limit=limit // 3)
        
        for post in posts:
            if post.id in seen_ids:
                continue
            if len(signals) >= limit:
                break
                
            seen_ids.add(post.id)
            signals.append(RawSignal(
                id=post.id,
                title=post.title,
                text=post.selftext or "",
                url=f"https://reddit.com{post.permalink}",
                score=post.score,
                created_utc=post.created_utc,
                subreddit=subreddit,
                signal_type="post"
            ))
    
    return signals


def get_comments(subreddit: str, limit: int = 500) -> list[RawSignal]:
    """
    Collect comments from a subreddit.
    
    Args:
        subreddit: Subreddit name without r/
        limit: Maximum number of comments to collect
        
    Returns:
        List of RawSignal objects
    """
    reddit = get_reddit_client()
    sub = reddit.subreddit(subreddit)
    signals = []
    
    for comment in sub.comments(limit=limit):
        # Skip very short comments
        if len(comment.body) < 50:
            continue
            
        signals.append(RawSignal(
            id=comment.id,
            title="",  # Comments don't have titles
            text=comment.body,
            url=f"https://reddit.com{comment.permalink}",
            score=comment.score,
            created_utc=comment.created_utc,
            subreddit=subreddit,
            signal_type="comment"
        ))
        
        if len(signals) >= limit:
            break
    
    return signals


def collect_all(subreddit: str, post_limit: int = 500, comment_limit: int = 500) -> list[RawSignal]:
    """
    Collect both posts and comments from a subreddit.
    
    Args:
        subreddit: Subreddit name without r/
        post_limit: Maximum posts to collect
        comment_limit: Maximum comments to collect
        
    Returns:
        Combined list of RawSignal objects
    """
    posts = get_posts(subreddit, post_limit)
    comments = get_comments(subreddit, comment_limit)
    return posts + comments
