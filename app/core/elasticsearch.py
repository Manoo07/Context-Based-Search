"""
Elasticsearch client configuration and initialization.
"""
from elasticsearch import AsyncElasticsearch
from app.core.config import get_settings

# Global Elasticsearch client instance
es_client: AsyncElasticsearch | None = None


async def get_es_client() -> AsyncElasticsearch:
    """
    Get or create Elasticsearch client instance.
    
    Returns:
        AsyncElasticsearch: Configured Elasticsearch client
    """
    global es_client
    
    settings = get_settings()
    
    if es_client is None:
        es_client = AsyncElasticsearch(
            hosts=[settings.ELASTICSEARCH_URL],
            request_timeout=30,
            max_retries=3,
            retry_on_timeout=True
        )
    
    return es_client


async def close_es_client():
    """Close Elasticsearch client connection."""
    global es_client
    if es_client is not None:
        await es_client.close()
        es_client = None
