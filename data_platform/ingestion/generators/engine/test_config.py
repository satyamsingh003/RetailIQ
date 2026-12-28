from .generation_config import GenerationConfig


def test_total_batches():
    config = GenerationConfig(
        total_orders=1_000_000,
        batch_size=10_000,
    )

    assert config.total_batches == 100


def test_partial_batch():
    config = GenerationConfig(
        total_orders=1_000_005,
        batch_size=10_000,
    )

    assert config.total_batches == 101


def test_invalid_batch_size():
    try:
        GenerationConfig(batch_size=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError")