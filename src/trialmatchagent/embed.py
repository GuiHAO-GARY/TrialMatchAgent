from trialmatchagent.config import DATABASE_URL, EMBEDDING_MODEL
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

def build_text(title, conditions, summary) -> str:
    if isinstance(conditions, list):
        conditions = ", ".join(conditions)
    parts = []
    for k, v in zip(('Title', 'Conditions', 'Summary'), (title, conditions, summary)):
        if v:
            parts.append(f"{k}: {v}")
    return "\n".join(parts)





def main():
    model = SentenceTransformer(EMBEDDING_MODEL)
    with psycopg.connect(DATABASE_URL) as conn:
        num = 0
        query = """
            SELECT nct_id, title, conditions, summary FROM trials
            WHERE embedding IS NULL LIMIT 64
        """
        register_vector(conn)
        while True:
            with conn.cursor() as cur:
                cur.execute(query)
                rows = cur.fetchall()
                if len(rows) == 0:
                    break

                texts = [build_text(title, conditions, summary) for _, title, conditions, summary in rows]
                vecs = model.encode(texts, normalize_embeddings=True)
                cur.executemany("UPDATE trials SET embedding = %s WHERE nct_id = %s", tuple((vecs[i], row[0]) for i, row in enumerate(rows)))
            conn.commit()
            num += 1
            print(f"Number {num} Commit: {len(rows)} records of embedding are created")

if __name__ == "__main__":
    main()