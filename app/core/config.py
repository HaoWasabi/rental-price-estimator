
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    LAND_PRICE_API_URL: str = (
        "http://localhost:8001/api/v1/land-prices"
    )

    LAND_PRICE_API_TIMEOUT: float = 15.0

    MARKET_COEFFICIENT: float = 1.3
    CONSTRUCTION_COST: float = 6_000_000

    ANNUAL_YIELD: float = 0.06
    OCCUPANCY_RATE: float = 0.90
    OPERATING_COST_RATIO: float = 0.10
    USABLE_RATIO: float = 0.80

    PRICE_MARGIN: float = 0.15
    PRICE_ROUNDING: int = 50_000

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
