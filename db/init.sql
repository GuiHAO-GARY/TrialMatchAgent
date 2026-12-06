CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS trials (
    nct_id          TEXT PRIMARY KEY,
    title           TEXT NOT NULL,
    conditions      TEXT,
    summary         TEXT,
    criteria        TEXT,
    min_age_years   REAL,
    max_age_years   REAL,
    sex             TEXT,
    status          TEXT,
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now(),

    tsv tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(conditions, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(summary, '')), 'B')
    ) STORED,

    embedding vector(384)
);

CREATE INDEX IF NOT EXISTS trials_tsv_idx ON trials USING GIN (tsv);
CREATE INDEX IF NOT EXISTS trials_embedding_idx ON trials USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS trials_status_idx ON trials (status);