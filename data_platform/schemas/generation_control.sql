CREATE TABLE IF NOT EXISTS retail.generation_runs (
    run_id UUID PRIMARY KEY,
    generator_name VARCHAR(100) NOT NULL,
    total_records BIGINT NOT NULL,
    batch_size INTEGER NOT NULL,
    random_seed BIGINT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'RUNNING',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,

    CONSTRAINT chk_generation_runs_total
        CHECK (total_records > 0),

    CONSTRAINT chk_generation_runs_batch
        CHECK (batch_size > 0),

    CONSTRAINT chk_generation_runs_status
        CHECK (status IN ('RUNNING', 'COMPLETED', 'FAILED'))
);


CREATE TABLE IF NOT EXISTS retail.generation_batches (
    run_id UUID NOT NULL,
    batch_number INTEGER NOT NULL,
    start_index BIGINT NOT NULL,
    end_index BIGINT NOT NULL,
    record_count BIGINT NOT NULL,
    committed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    PRIMARY KEY (run_id, batch_number),

    CONSTRAINT fk_generation_batches_run
        FOREIGN KEY (run_id)
        REFERENCES retail.generation_runs(run_id),

    CONSTRAINT chk_generation_batches_number
        CHECK (batch_number > 0),

    CONSTRAINT chk_generation_batches_range
        CHECK (end_index > start_index),

    CONSTRAINT chk_generation_batches_count
        CHECK (record_count = end_index - start_index)
);