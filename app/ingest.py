from .db import connect
from .rag import chunks, embed, model


def ingest():
    version = model()
    records = list(chunks().values())
    if len(records) != 7:
        raise ValueError("Expected seven approved sections")
    vectors = (
        [embed(f"{r.section}: {r.body}") for r in records]
        if version != "offline"
        else []
    )
    with connect("postgres") as db:
        if (
            vectors
            or db.execute(
                "SELECT 1 FROM pg_available_extensions WHERE name='vector'"
            ).fetchone()
        ):
            db.execute("CREATE EXTENSION IF NOT EXISTS vector")
            db.execute(
                "ALTER TABLE policies ADD COLUMN IF NOT EXISTS embedding vector(768)"
            )
        db.execute("DELETE FROM policies")
        for i, r in enumerate(records):
            db.execute(
                "INSERT INTO policies(section,document,body,model) VALUES (%s,%s,%s,%s)",
                (*r, version),
            )
            if vectors:
                db.execute(
                    "UPDATE policies SET embedding=%s::vector WHERE section=%s",
                    (vectors[i], r.section),
                )
    print(f"Loaded {len(records)} sections ({version})")


if __name__ == "__main__":
    ingest()
