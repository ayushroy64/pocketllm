import redis
import os
from typing import Optional

# Get the Redis host from the environment variable set in docker-compose.yml
REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
CACHE_EXPIRATION_SECONDS = 3600  # 1 hour

try:
    # Initialize the Redis connection pool
    redis_pool = redis.ConnectionPool(host=REDIS_HOST, port=6379, db=0, decode_responses=True)
    redis_client = redis.Redis(connection_pool=redis_pool)
    # Test the connection
    redis_client.ping()
    print(f"Successfully connected to Redis at {REDIS_HOST}")
except redis.exceptions.ConnectionError as e:
    print(f"Error: Could not connect to Redis at {REDIS_HOST}. Caching will be disabled. Details: {e}")
    redis_client = None

def set_cache(key: str, value: str):
    """
    Set a value in the Redis cache with a 1-hour expiration.
    """
    if redis_client:
        try:
            redis_client.setex(key, CACHE_EXPIRATION_SECONDS, value)
        except redis.exceptions.ConnectionError as e:
            print(f"Error setting cache for key '{key}': {e}")

def get_cache(key: str) -> Optional[str]:
    """
    Get a value from the Redis cache.
    Returns None if the key does not exist or Redis is down.
    """
    if redis_client:
        try:
            return redis_client.get(key)
        except redis.exceptions.ConnectionError as e:
            print(f"Error getting cache for key '{key}': {e}")
    return None