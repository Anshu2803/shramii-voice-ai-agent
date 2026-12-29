"""Database layer.

PostgreSQL = structured, relational, must-not-double-book data
(customers, visits, technicians, waiting list, call responses, schedule).
MongoDB = flexible documents (transcripts, extracted JSON, decision logs)
whose shape varies per call.

With DATABASE_URL / MONGO_URL set (see docker-compose.yml) writes go to the
real databases. Without them, the same records are kept in memory and dumped
to output/ as JSON so the demo still shows exactly what would be stored.
"""
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "output"


class Store:
    def __init__(self):
        self.call_responses = []      # -> PostgreSQL call_responses
        self.documents = []           # -> MongoDB call_documents
        self.pg = None
        self.mongo = None
        if os.getenv("DATABASE_URL"):
            import psycopg
            self.pg = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
        if os.getenv("MONGO_URL"):
            from pymongo import MongoClient
            self.mongo = MongoClient(os.environ["MONGO_URL"])["shramii"]

    def save_call_response(self, visit_id, keypress, outcome):
        row = {"visit_id": visit_id, "keypress": keypress, "outcome": outcome}
        self.call_responses.append(row)
        if self.pg:
            self.pg.execute(
                "INSERT INTO call_responses (visit_id, keypress, outcome) VALUES (%s,%s,%s)",
                (visit_id, keypress, outcome),
            )

    def save_document(self, doc):
        self.documents.append(doc)
        if self.mongo is not None:
            self.mongo.call_documents.insert_one(dict(doc))

    def dump(self):
        OUT.mkdir(exist_ok=True)
        (OUT / "postgres_call_responses.json").write_text(
            json.dumps(self.call_responses, indent=2, ensure_ascii=False), encoding="utf-8")
        (OUT / "mongo_call_documents.json").write_text(
            json.dumps(self.documents, indent=2, ensure_ascii=False), encoding="utf-8")
