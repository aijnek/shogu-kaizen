import threading
import webbrowser
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db import init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="保育所 処遇改善等加算 申請支援システム", lifespan=lifespan)

# 開発時（Vite dev server からのアクセス）用
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


def _register_routers() -> None:
    from app.api import calculations, export, facilities, masters_api, plans

    app.include_router(masters_api.router)
    app.include_router(facilities.router)
    app.include_router(plans.router)
    app.include_router(calculations.router)
    app.include_router(export.router)


_register_routers()

# ビルド済みフロントエンドがあれば配信（本番/ローカル配布時）
if settings.static_dir.is_dir():
    app.mount("/", StaticFiles(directory=settings.static_dir, html=True), name="static")


def run() -> None:
    if settings.open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(f"http://{settings.host}:{settings.port}")).start()
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    run()
