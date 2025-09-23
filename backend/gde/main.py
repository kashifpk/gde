from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI  #, Request
# from fastapi.responses import RedirectResponse, Response

from starlette.middleware.cors import CORSMiddleware
# from starlette.middleware.sessions import SessionMiddleware

from .api import router as api_router, node_type_api_router, collections_config_api_router
from .settings import get_settings
from .log_config import configure_logging
from .app_init import app_init, app_cleanup
configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    "Code that runs before application startup and shutdown"
    app_init()

    yield

    # clean up app globals
    app_cleanup()


app = FastAPI(title="Graph Data Explorer API", debug=settings.debug, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:3333', 'http://127.0.0.1:3333', 'http://localhost:3000', 'http://localhost:3334'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(node_type_api_router, prefix="/api")
app.include_router(collections_config_api_router, prefix="/api")

# include_app_routers(app)
