import redis
import os

# Connect to Redis (optional for now)
r = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=6379,
    decode_responses=True,
    socket_connect_timeout=1,
)

def cycle(payload):
    """Cold-Fold core operator.

    Each cycle is logged to Redis when Redis is reachable. Redis is
    optional: if it is down or absent the cycle still runs.
    """
    try:
        r.lpush("coldfold:cycles", str(payload))
    except redis.exceptions.RedisError:
        pass
    return {"status": "ok", "payload": payload}

if __name__ == "__main__":
    print("Cold-Fold Engine Online")
