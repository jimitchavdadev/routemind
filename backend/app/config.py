from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://routemind:routemind_dev_secret@127.0.0.1:5462/routemind"
    redis_url: str = "redis://127.0.0.1:6462"
    osrm_url: str = "http://127.0.0.1:5000"
    backend_port: int = 4112

    model_config = {"env_file": "../.env", "extra": "ignore"}


settings = Settings()
