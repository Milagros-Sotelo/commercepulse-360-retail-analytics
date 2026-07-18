# Database

Start PostgreSQL with `docker compose up postgres`, apply `sql/01_star_schema.sql`, then run the pipeline with `--database-url`. The loader writes source, quality and analytical frames in transaction-scoped batches.

