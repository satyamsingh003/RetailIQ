CREATE TABLE IF NOT EXISTS retail.generation_test_records(
    run_id UUID NOT NULL,
    batch_number INTEGER NOT NULL,
    record_index BIGINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (run_id,record_index)
)