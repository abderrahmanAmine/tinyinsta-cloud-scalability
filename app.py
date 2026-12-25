"""Local demo with synthetic data. No credentials or cloud writes."""
import re
from time import perf_counter
from flask import Flask, jsonify, request
from timeline import timeline


class DemoFeed:
    def follows(self, user):
        return [f"demo{i}" for i in range(100)] if user == "demo" else []

    def fetch(self, authors, limit):
        return sorted(
            [{"author": name, "created": int(name[4:]) if name != "demo" else 100,
              "content": f"Sample from {name}"} for name in authors
             if re.fullmatch(r"demo(?:[0-9]{1,2})?", name)],
            key=lambda row: row["created"], reverse=True
        )[:limit]


def create_app(feed=None):
    app = Flask(__name__)
    feed = feed or DemoFeed()

    @app.get("/api/timeline")
    def read():
        user = request.args.get("user", "")
        limit = request.args.get("limit", "20")
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", user):
            return jsonify(error="Invalid user"), 400
        if not re.fullmatch(r"[0-9]{1,3}", limit) or not 1 <= int(limit) <= 100:
            return jsonify(error="Invalid limit"), 400
        start = perf_counter()
        posts = timeline(user, feed.follows(user), feed.fetch, int(limit))
        elapsed = (perf_counter() - start) * 1000
        response = jsonify(user=user, items=posts, count=len(posts))
        response.headers["Server-Timing"] = f"timeline;dur={elapsed:.2f}"
        return response

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=8080)
