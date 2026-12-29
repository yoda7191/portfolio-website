import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.crud import get_visible_project_by_slug, get_visible_projects
from app.models import Base
from app.utils import render_markdown_safe

# Logging setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
UPLOADS_DIR = Path("uploads")

# Ensure directories exist
STATIC_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # We rely on Alembic for schema creation now,
    # but keep a safety check for fresh installs if desired.
    # For production, remove this or make it conditional.
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        logger.warning(f"Could not auto-create tables (expected if migrated): {e}")

    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

# Mount static files BEFORE defining routes
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Mount user-uploaded media (GIFs/Videos)
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def render(
    request: Request,
    template_name: str,
    context: dict[str, Any] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    ctx = context or {}
    ctx["request"] = request  # Inject request for nav highlighting
    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context=ctx,
        status_code=status_code,
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error(f"Database error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal database error"},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(f"Unhandled error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


@app.get("/", response_class=HTMLResponse)
async def home(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    async with AsyncSessionLocal() as session:
        # Show top 3 featured or latest visible
        projects = await get_visible_projects(db, limit=3)

    return render(
        request,
        "index.html",
        {"projects": projects},
    )


@app.get("/projects", response_class=HTMLResponse)
async def projects_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    async with AsyncSessionLocal() as session:
        projects = await get_visible_projects(db)

    return render(
        request,
        "projects.html",
        {"projects": projects},
    )


@app.get("/projects/{slug}", response_class=HTMLResponse)
async def project_detail(
    request: Request, 
    slug: str,
    db: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    async with AsyncSessionLocal() as session:
        project = await get_visible_project_by_slug(db, slug)

    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    # Prepare rendered markdown
    details_html = render_markdown_safe(project.details_markdown)

    return render(
        request,
        "project_detail.html",
        {
            "project": project,
            "details_html": details_html,
        },
    )


@app.get("/about", response_class=HTMLResponse)
async def about_page(request: Request) -> HTMLResponse:
    return render(request, "about.html", {})


@app.get("/robots.txt", response_class=PlainTextResponse)
async def robots() -> PlainTextResponse:
    return PlainTextResponse("User-agent: *\nAllow: /\nSitemap: http://localhost:8000/sitemap.xml\n")