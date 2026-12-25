"""Read-only timeline. The storage adapter can be replaced in tests."""
from heapq import merge
from itertools import islice
from operator import itemgetter

BY_DATE = itemgetter("created")


def timeline(user, follows, fetch, limit=20):
    """Fetch up to limit posts per group, then merge newest-first streams."""
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    authors = sorted({user, *follows})
    streams = [fetch(authors[i:i + 30], limit) for i in range(0, len(authors), 30)]
    return list(islice(merge(*streams, key=BY_DATE, reverse=True), limit))


class DatastoreFeed:
    def __init__(self, client):
        self.client = client

    def follows(self, user):
        entity = self.client.get(self.client.key("User", user))
        return (entity or {}).get("follows", [])

    def fetch(self, authors, limit):
        from google.cloud.datastore.query import PropertyFilter
        query = self.client.query(kind="Post")
        query.add_filter(filter=PropertyFilter("author", "IN", authors))
        query.order = ["-created"]
        return query.fetch(limit=limit)
