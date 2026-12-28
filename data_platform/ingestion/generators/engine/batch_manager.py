
from dataclasses import dataclass
from typing import Iterator

from .generation_config import GenerationConfig


@dataclass(frozen=True)
class Batch:
    batch_number: int
    start_index: int
    end_index: int

    @property
    def record_count(self) -> int:
        return self.end_index - self.start_index


def generate_batches(
    config: GenerationConfig,
) -> Iterator[Batch]:

    batch_number = 1

    for start_index in range(
        0,
        config.total_orders,
        config.batch_size,
    ):
        end_index = min(
            start_index + config.batch_size,
            config.total_orders,
        )

        yield Batch(
            batch_number=batch_number,
            start_index=start_index,
            end_index=end_index,
        )

        batch_number += 1
