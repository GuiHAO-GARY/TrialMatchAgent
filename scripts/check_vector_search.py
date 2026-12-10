from trialmatchagent.config import DATABASE_URL, EMBEDDING_MODEL
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

with psycopg.connect(DATABASE_URL) as conn:
    register_vector(conn)
    prefix = "Represent this sentence for searching relevant passages: "
    query = "EGFR mutant non-small cell lung cancer"
    model = SentenceTransformer(EMBEDDING_MODEL)
    embedding = model.encode(prefix+query)

    rows = conn.execute(
        "SELECT nct_id, title, embedding <=> %s AS dist FROM trials ORDER BY embedding <=> %s LIMIT 5", 
        (embedding, embedding)
    ).fetchall()

    print(rows)