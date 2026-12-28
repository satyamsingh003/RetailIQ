from typing import Callable
from uuid import UUID

from psycopg import Connection

from ..config import get_db_connection
from .batch_manager import Batch
from .generation_config import GenerationConfig

def register_generation_run(
    run_id:UUID,
    generator_name:str,
    config: GenerationConfig
)->bool:
    """
    Register a generation run 

    Returns:
        TRUE: A new run was registered
        FALSE: An existing run with matching configuration as found
    """

    query="""
    INSERT INTO retail.generation_runs(
        run_id,
        generator_name,
        total_records,
        batch_size,
        random_seed
    )
    VALUES (%s,%s,%s,%s,%s)
    ON CONFLICT(run_id) DO NOTHING
    RETURNING run_id;
    """

    with get_db_connection() as connection:
        with connection.transaction():
            with connection.cursor() as cursor:
                cursor.execute(
                    query,
                    (
                        run_id,
                        generator_name,
                        config.total_orders,
                        config.batch_size,
                        config.random_seed,
                    ),
                    )
                inserted = cursor.fetchone() is not None

                cursor.execute(
                    """
                    SELECT
                        generator_name,
                        total_records,
                        batch_size,
                        random_seed
                    FROM retail.generation_runs
                    WHERE run_id = %s;
                    """,
                    (run_id,),
                )

                existing_run = cursor.fetchone()

                if existing_run is None:
                    raise RuntimeError(
                        f"Generation run {run_id} could not be registered."
                    )

                expected = (
                    generator_name,
                    config.total_orders,
                    config.batch_size,
                    config.random_seed,
                )

                if existing_run != expected:
                    raise ValueError(
                        "The run_id already exists with a different "
                        "generation configuration."
                    )

    return inserted


def is_batch_committed(
    connection: Connection,
    run_id: UUID,
    batch_number: int,
) -> bool:
    """Check whether a batch has already been committed."""

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT 1
            FROM retail.generation_batches
            WHERE run_id = %s
              AND batch_number = %s;
            """,
            (run_id, batch_number),
        )

        return cursor.fetchone() is not None


# def execute_batch_atomically(
#     connection: Connection,
#     run_id: UUID,
#     batch: Batch,
#     write_records: Callable[[Connection], None],
# ) -> bool:
#     """
#     Write batch records and checkpoint in one transaction.

#     Returns:
#         True: Batch was processed and committed.
#         False: Batch was already committed.

#     The write_records callback MUST use the supplied connection.
#     It must not commit or open another database connection.
#     """

#     if batch.start_index < 0:
#         raise ValueError("Batch start_index cannot be negative.")

#     if batch.end_index <= batch.start_index:
#         raise ValueError("Batch end_index must exceed start_index.")

#     if batch.record_count <= 0:
#         raise ValueError("Batch must contain at least one record.")

#     with connection.transaction():
#         with connection.cursor() as cursor:
#             cursor.execute(
#                 """
#                 INSERT INTO retail.generation_batches (
#                     run_id,
#                     batch_number,
#                     start_index,
#                     end_index,
#                     record_count
#                 )
#                 VALUES (%s, %s, %s, %s, %s)
#                 ON CONFLICT (run_id, batch_number) DO NOTHING
#                 RETURNING batch_number;
#                 """,
#                 (
#                     run_id,
#                     batch.batch_number,
#                     batch.start_index,
#                     batch.end_index,
#                     batch.record_count,
#                 ),
#             )

#             claimed_batch = cursor.fetchone()

#         if claimed_batch is None:
#             with connection.cursor() as cursor:
#                 cursor.execute(
#                     """ SELECT start_index,end_index,record_count from retail.generation_batches
#                     where run_id=%s and batch_number=%s;""",
#                     (run_id,batch.batch_number)
#                 )
#                 existing_batch=cursor.fetchone()
#             if existing_batch is None:
#                 raise RuntimeError("Batch conflict detected , but existing batch", "could not be found")

#             expected_batch=(
#                 batch.start_index,
#                 batch.end_index,
#                 batch.record_count
#             )

#             if existing_batch!=expected_batch:
#                 raise ValueError(f"Batch {batch.batch_number} already exists "
#             "with different boundaries.")
#             return False


#         # The business records must be written using this same connection.
#         # Any exception rolls back both the records and the ledger entry.
#         write_records(connection)

#     return True




def execute_batch_atomically(
    connection: Connection,
    run_id: UUID,
    batch: Batch,
    write_records: Callable[[Connection], None],
) -> bool:
    """
    Write business records and their checkpoint atomically.

    Returns:
        True: Batch was processed.
        False: Batch was already committed.

    The write_records callback must use the supplied connection.
    It must not commit or open another database connection.
    """

    # Basic batch validation
    if batch.batch_number <= 0:
        raise ValueError("Batch number must be greater than zero.")

    if batch.start_index < 0:
        raise ValueError("Batch start_index cannot be negative.")

    if batch.end_index <= batch.start_index:
        raise ValueError("Batch end_index must exceed start_index.")

    if batch.record_count != batch.end_index - batch.start_index:
        raise ValueError("Batch record_count does not match its boundaries.")

    with connection.transaction():

        # 1. Retrieve the registered generation configuration.
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    total_records,
                    batch_size,
                    status
                FROM retail.generation_runs
                WHERE run_id = %s;
                """,
                (run_id,),
            )

            generation_run = cursor.fetchone()

        if generation_run is None:
            raise ValueError(f"Generation run {run_id} does not exist.")

        total_records, batch_size, status = generation_run

        # 2. Validate the expected batch boundaries.
        if batch.batch_number > (
            (total_records + batch_size - 1) // batch_size
        ):
            raise ValueError("Batch number exceeds the registered run.")

        expected_start = (batch.batch_number - 1) * batch_size
        expected_end = min(
            expected_start + batch_size,
            total_records,
        )

        if (
            batch.start_index != expected_start
            or batch.end_index != expected_end
        ):
            raise ValueError(
                f"Invalid boundaries for batch {batch.batch_number}. "
                f"Expected [{expected_start}, {expected_end}), "
                f"received [{batch.start_index}, {batch.end_index})."
            )

        # 3. Only RUNNING runs can accept new batches.
        if status != "RUNNING":
            raise ValueError(
                f"Generation run {run_id} is {status}, not RUNNING."
            )

        # 4. Claim the batch.
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO retail.generation_batches (
                    run_id,
                    batch_number,
                    start_index,
                    end_index,
                    record_count
                )
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (run_id, batch_number) DO NOTHING
                RETURNING batch_number;
                """,
                (
                    run_id,
                    batch.batch_number,
                    batch.start_index,
                    batch.end_index,
                    batch.record_count,
                ),
            )

            claimed_batch = cursor.fetchone()

        # 5. Another worker already claimed this batch.
        if claimed_batch is None:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        start_index,
                        end_index,
                        record_count
                    FROM retail.generation_batches
                    WHERE run_id = %s
                      AND batch_number = %s;
                    """,
                    (run_id, batch.batch_number),
                )

                existing_batch = cursor.fetchone()

            if existing_batch is None:
                raise RuntimeError(
                    "Batch conflict detected, but existing batch "
                    "could not be found."
                )

            expected_batch = (
                batch.start_index,
                batch.end_index,
                batch.record_count,
            )

            if existing_batch != expected_batch:
                raise ValueError(
                    f"Batch {batch.batch_number} already exists "
                    "with different boundaries."
                )

            return False

        # 6. Write business records using the same transaction.
        write_records(connection)

    return True

