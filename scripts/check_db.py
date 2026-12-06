import numpy as np
import psycopg
from pgvector.psycopg import register_vector

DSN = "postgresql://trialmatch:trialmatch@localhost:5432/trialmatch"

with psycopg.connect(DSN) as conn:
    register_vector(conn)
    conn.execute(
        """
        INSERT INTO trials (nct_id, title, conditions, summary, embedding)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (nct_id) DO NOTHING 
        """,
        ("NCT_TEST", "Pembrolizumab in NSCLC", "Non-small Cell Lung Cancer", "A phase 2 study", np.random.randn(384).astype(np.float32))
    )
    print(conn.execute("SELECT nct_id, tsv FROM trials").fetchall())
    conn.execute("DELETE FROM trials WHERE nct_id = 'NCT_TEST'")