"""Verify that a canonical event exists in both live serving projections."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from velocisync.cli.run_projections import _environment
from velocisync.projections.redis_projection import RedisProjection


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify one event in MongoDB and Redis.")
    parser.add_argument("--event-id", required=True)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    values = _environment(args.env_file)
    from pymongo import MongoClient
    import redis

    mongo_client = MongoClient(
        f"mongodb://{values['MONGO_INITDB_ROOT_USERNAME']}:{values['MONGO_INITDB_ROOT_PASSWORD']}@localhost:27017/admin"
    )
    redis_client = redis.Redis(host="localhost", port=6379, password=values["REDIS_PASSWORD"], decode_responses=True)
    try:
        document = mongo_client[values["MONGO_DATABASE"]]["activity_events"].find_one({"_id": args.event_id})
        cached = redis_client.get(RedisProjection.key(args.event_id))
        result = {"event_id": args.event_id, "mongo_present": document is not None, "redis_present": cached is not None}
        print(json.dumps(result))
        if not all((result["mongo_present"], result["redis_present"])):
            raise SystemExit("Projection verification failed")
    finally:
        mongo_client.close()
        redis_client.close()


if __name__ == "__main__":
    main()
