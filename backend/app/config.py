from pathlib import Path

from pydantic_settings import BaseSettings

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """環境変数で上書き可能な設定（AWS移行時は環境変数で切り替える）。"""

    database_url: str = f"sqlite:///{PROJECT_ROOT / 'data' / 'app.db'}"
    output_dir: Path = PROJECT_ROOT / "data" / "output"
    host: str = "127.0.0.1"
    port: int = 8000
    open_browser: bool = False
    static_dir: Path = BACKEND_DIR / "app" / "static"

    model_config = {"env_prefix": "SHOGU_"}


settings = Settings()
