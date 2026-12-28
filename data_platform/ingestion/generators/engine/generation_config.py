from dataclasses import dataclass

@dataclass(frozen=True)
class GenerationConfig:
    total_orders:int=1_000_000
    batch_size:int=10_000
    random_seed:int=42

    def __post_init__(self):
        if self.total_orders<=0:
            raise ValueError("Total orders must be greater than zero")
        if self.batch_size<=0:
            raise ValueError("Total batch size should be greater than zero")


    @property
    def total_batches(self)->int:
        return(
            self.total_orders+self.batch_size-1
        )//self.batch_size