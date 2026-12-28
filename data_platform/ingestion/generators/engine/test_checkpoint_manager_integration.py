
import uuid
from uuid import uuid4

import pytest

from ..config import get_db_connection
from .batch_manager import Batch
from .checkpoint_manager import (
    register_generation_run,
    is_batch_committed,
    execute_batch_atomically,
)
from .generation_config import GenerationConfig
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import sleep


@pytest.fixture
def generation_run():
    run_id = uuid.uuid4()

    config = GenerationConfig(
        total_orders=100,
        batch_size=10,
        random_seed=42,
    )

    register_generation_run(
        run_id=run_id,
        generator_name="integration_test",
        config=config,
    )

    yield run_id, config

    # Clean up only this test's data.
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM retail.generation_test_records
                WHERE run_id = %s;
                """,
                (run_id,),
            )

            cursor.execute(
                """
                DELETE FROM retail.generation_batches
                WHERE run_id = %s;
                """,
                (run_id,),
            )

            cursor.execute(
                """
                DELETE FROM retail.generation_runs
                WHERE run_id = %s;
                """,
                (run_id,),
            )


def make_batch():
    return Batch(
        batch_number=1,
        start_index=0,
        end_index=10,
    )


def make_writer(run_id, batch):
    def writer(connection):
        with connection.cursor() as cursor:
            cursor.executemany(
                """
                INSERT INTO retail.generation_test_records (
                    run_id,
                    batch_number,
                    record_index
                )
                VALUES (%s, %s, %s);
                """,
                [
                    (run_id, batch.batch_number, index)
                    for index in range(
                        batch.start_index,
                        batch.end_index,
                    )
                ],
            )

    return writer


def count_test_records(run_id):
    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT COUNT(*)
                FROM retail.generation_test_records
                WHERE run_id = %s;
                """,
                (run_id,),
            )

            return cursor.fetchone()[0]


def test_batch_commit_and_duplicate_protection(generation_run):
    run_id, _ = generation_run
    batch = make_batch()

    with get_db_connection() as connection:
        result = execute_batch_atomically(
            connection,
            run_id,
            batch,
            make_writer(run_id, batch),
        )

    assert result is True
    assert count_test_records(run_id) == 10

    with get_db_connection() as connection:
        result = execute_batch_atomically(
            connection,
            run_id,
            batch,
            make_writer(run_id, batch),
        )

    assert result is False
    assert count_test_records(run_id) == 10


def test_failed_batch_rolls_back_data_and_checkpoint(
    generation_run,
):
    run_id, _ = generation_run
    batch = make_batch()

    def failing_writer(connection):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO retail.generation_test_records (
                    run_id,
                    batch_number,
                    record_index
                )
                VALUES (%s, %s, %s);
                """,
                (run_id, batch.batch_number, 0),
            )

        raise RuntimeError("Simulated batch failure")

    with get_db_connection() as connection:
        with pytest.raises(
            RuntimeError,
            match="Simulated batch failure",
        ):
            execute_batch_atomically(
                connection,
                run_id,
                batch,
                failing_writer,
            )

    assert count_test_records(run_id) == 0

    with get_db_connection() as connection:
        assert is_batch_committed(
            connection,
            run_id,
            batch.batch_number,
        ) is False


def test_failed_batch_can_be_retried(generation_run):
    run_id, _ = generation_run
    batch = make_batch()

    def failing_writer(connection):
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO retail.generation_test_records (
                    run_id,
                    batch_number,
                    record_index
                )
                VALUES (%s, %s, %s);
                """,
                (run_id, batch.batch_number, 0),
            )

        raise RuntimeError("Simulated failure")

    with get_db_connection() as connection:
        with pytest.raises(RuntimeError):
            execute_batch_atomically(
                connection,
                run_id,
                batch,
                failing_writer,
            )

    with get_db_connection() as connection:
        result = execute_batch_atomically(
            connection,
            run_id,
            batch,
            make_writer(run_id, batch),
        )

    assert result is True
    assert count_test_records(run_id) == 10


def test_generation_run_registration_is_idempotent(
    generation_run,
):
    run_id, config = generation_run

    result = register_generation_run(
        run_id=run_id,
        generator_name="integration_test",
        config=config,
    )

    assert result is False


def test_generation_run_rejects_changed_configuration(
    generation_run,
):
    run_id, _ = generation_run

    different_config = GenerationConfig(
        total_orders=200,
        batch_size=10,
        random_seed=42,
    )

    with pytest.raises(ValueError):
        register_generation_run(
            run_id=run_id,
            generator_name="integration_test",
            config=different_config,
        )

def test_existing_batch_with_different_range_is_rejected(
    generation_run,
):
    run_id, _ = generation_run

    original_batch = Batch(
        batch_number=1,
        start_index=0,
        end_index=10,
    )

    different_batch = Batch(
        batch_number=1,
        start_index=10,
        end_index=20,
    )

    with get_db_connection() as connection:
        result = execute_batch_atomically(
            connection,
            run_id,
            original_batch,
            make_writer(run_id, original_batch),
        )

    assert result is True

    with get_db_connection() as connection:
        with pytest.raises(
            ValueError,
            match="Invalid boundaries",
        ):
            execute_batch_atomically(
                connection,
                run_id,
                different_batch,
                make_writer(run_id, different_batch),
            )

    assert count_test_records(run_id) == 10

def test_nonexistent_generation_run_is_rejected():
    unknown_run_id = uuid4()
    batch = Batch(
        batch_number=1,
        start_index=0,
        end_index=10,
    )

    with get_db_connection() as connection:
        with pytest.raises(
            ValueError,
            match="does not exist",
        ):
            execute_batch_atomically(
                connection,
                unknown_run_id,
                batch,
                make_writer(unknown_run_id, batch),
            )

def test_batch_number_beyond_registered_run_is_rejected(generation_run):
    run_id, _ = generation_run

    invalid_batch = Batch(
        batch_number=11,
        start_index=100,
        end_index=110,
    )

    with get_db_connection() as connection:
        with pytest.raises(
            ValueError,
            match="exceeds the registered run",
        ):
            execute_batch_atomically(
                connection,
                run_id,
                invalid_batch,
                make_writer(run_id, invalid_batch),
            )

def test_completed_generation_run_rejects_new_batches(generation_run):
    run_id, _ = generation_run

    with get_db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE retail.generation_runs
                SET status = 'COMPLETED',
                    completed_at = NOW()
                WHERE run_id = %s;
                """,
                (run_id,),
            )

    batch = Batch(
        batch_number=1,
        start_index=0,
        end_index=10,
    )

    with get_db_connection() as connection:
        with pytest.raises(
            ValueError,
            match="not RUNNING",
        ):
            execute_batch_atomically(
                connection,
                run_id,
                batch,
                make_writer(run_id, batch),
            )