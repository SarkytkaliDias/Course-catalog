from sqlalchemy import select
from db import SessionLocal
from models import Course
from ai import index_one


def reindex():
    with SessionLocal() as db:
        ids = db.scalars(select(Course.id)).all()
        results = [index_one(db, cid) for cid in ids]
        print(f"Indexed {results.count(True)}, current {results.count(False)}, deferred {results.count(None)}")
        return None not in results


if __name__ == "__main__":
    raise SystemExit(0 if reindex() else 1)
