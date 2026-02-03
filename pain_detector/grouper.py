"""
pain_detector/grouper.py
Pain point grouping using embeddings.
"""
import uuid
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from .models import PainPoint, PainCluster
from .config import settings


# Lazy load model
_model = None


def get_model() -> SentenceTransformer:
    """Get or create the embedding model."""
    global _model
    if _model is None:
        _model = SentenceTransformer('all-MiniLM-L6-v2')
    return _model


def get_embedding(text: str) -> np.ndarray:
    """
    Get embedding vector for text.
    
    Args:
        text: Text to embed
        
    Returns:
        Embedding vector
    """
    model = get_model()
    return model.encode(text)


def get_embeddings(texts: list[str]) -> np.ndarray:
    """
    Get embedding vectors for multiple texts.
    
    Args:
        texts: List of texts to embed
        
    Returns:
        Array of embedding vectors
    """
    model = get_model()
    return model.encode(texts)


def compute_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
    """
    Compute cosine similarity between two embeddings.
    
    Args:
        emb1: First embedding
        emb2: Second embedding
        
    Returns:
        Similarity score (0-1)
    """
    return float(cosine_similarity([emb1], [emb2])[0][0])


def group_pains(
    pains: list[PainPoint], 
    threshold: float = None
) -> list[PainCluster]:
    """
    Group similar pain points into clusters.
    
    Args:
        pains: List of PainPoint to cluster
        threshold: Similarity threshold (default from settings)
        
    Returns:
        List of PainCluster sorted by frequency (descending)
    """
    if threshold is None:
        threshold = settings.similarity_threshold
    
    if not pains:
        return []
    
    # Create text representations for embedding
    texts = [f"{p.who}: {p.problem}" for p in pains]
    
    # Get all embeddings at once (faster)
    embeddings = get_embeddings(texts)
    
    # Compute similarity matrix
    sim_matrix = cosine_similarity(embeddings)
    
    # Simple greedy clustering
    clusters = []
    used = set()
    
    for i in range(len(pains)):
        if i in used:
            continue
        
        # Start new cluster with this pain as representative
        cluster_indices = [i]
        used.add(i)
        
        # Find all similar pains
        for j in range(i + 1, len(pains)):
            if j not in used and sim_matrix[i][j] > threshold:
                cluster_indices.append(j)
                used.add(j)
        
        # Create cluster
        members = [pains[idx] for idx in cluster_indices]
        cluster = PainCluster(
            id=f"cluster_{uuid.uuid4().hex[:8]}",
            representative=members[0],
            members=members,
            frequency=len(members)
        )
        clusters.append(cluster)
    
    # Sort by frequency (most common first)
    clusters.sort(key=lambda c: c.frequency, reverse=True)
    
    return clusters
