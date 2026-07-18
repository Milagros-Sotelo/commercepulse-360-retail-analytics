# Architecture

```text
Synthetic source generator
        │
        ├── transactional: orders, items, payments, returns
        ├── digital: sessions, events, experiments
        ├── commercial: campaigns, spend, promotions
        └── operations: products, stores, inventory
        │
Quality and identity layer
        ├── schema checks
        ├── technical deduplication
        ├── rejection tables
        └── canonical customer keys
        │
Analytics marts
        ├── order economics
        ├── funnel
        ├── cohorts and RFM
        ├── campaign profitability
        ├── product and inventory
        └── experimentation
        │
Serving
        ├── PostgreSQL star schema
        ├── Streamlit application
        ├── Power BI datasets and DAX
        └── automated executive report
```

The sample profile is small enough for CI. The full profile implements the portfolio-scale counts specified in `config/project.yml`.

