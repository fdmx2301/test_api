from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/testdb"
    TEST_DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@db:5432/testdb"
    DEBUG: bool = False
    MAX_DEPTH: int = 5

    model_config = {"env_file": ".env", "extra": "ignore"}

settings = Settings()
