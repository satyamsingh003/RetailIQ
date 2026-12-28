
from .batch_manager import generate_batches
from .generation_config import GenerationConfig


def test_full_batches():
    config = GenerationConfig(
        total_orders=100_000,
        batch_size=10_000,
    )

    batches = list(generate_batches(config))

    assert len(batches) == 10
    assert batches[0].record_count == 10_000
    assert batches[-1].record_count == 10_000


def test_partial_final_batch():
    config = GenerationConfig(
        total_orders=25_000,
        batch_size=10_000,
    )

    batches = list(generate_batches(config))

    assert len(batches) == 3
    assert batches[-1].record_count == 5_000


def test_all_records_are_covered():
    config = GenerationConfig(
        total_orders=1_000_005,
        batch_size=10_000,
    )

    total = sum(
        batch.record_count
        for batch in generate_batches(config)
    )

    assert total == 1_000_005


def test_batch_ranges_are_contiguous():
    config = GenerationConfig(
        total_orders=25_000,
        batch_size=10_000,
    )

    batches = list(generate_batches(config))

    for previous, current in zip(batches, batches[1:]):
        assert previous.end_index == current.start_index
