"""
pain_detector/config.py
Configuration management via pydantic-settings.
"""
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Reddit API
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "PainDetector/0.1"
    
    # Claude API
    anthropic_api_key: str = ""
    
    # Paths
    db_path: Path = Path("data/pain_detector.db")
    output_dir: Path = Path("output")
    prompts_dir: Path = Path("prompts")
    
    # Defaults
    default_limit: int = 500
    extraction_batch_size: int = 20
    similarity_threshold: float = 0.75
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }


settings = Settings()
