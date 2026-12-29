import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import settings
from app.models import Project


async def seed_projects() -> None:
    engine = create_async_engine(settings.DATABASE_URL)
    Session = async_sessionmaker(bind=engine, expire_on_commit=False)

    projects_data = [
        {
            "slug": "tdx-ide",
            "title": "TDX IDE",
            "subtitle": "VS Code extension for TouchDesigner project awareness",
            "summary": (
                "TouchDesigner IDE is a VS Code extension that connects the editor "
                "to a running TouchDesigner project. It offers live operator and "
                "parameter autocomplete, remote Python execution, a parameter inspector "
                "and GLSL reload on save."
            ),
            "details_markdown": """
## Overview

TouchDesigner's built-in Text DAT editor is limiting for larger Python scripts and shaders. TouchDesigner IDE moves that work into VS Code while keeping the running project as the source of truth.

The system has two parts: a TypeScript extension and a Python bridge running inside TouchDesigner. They exchange JSON messages over a WebSocket. The extension asks for operator trees, parameters and DAT contents, and sends back code and edits.

## Design Decisions & Tradeoffs

### Bridge inside TouchDesigner, instead of static analysis
Autocomplete reflects the operators and custom parameters that actually exist. The cost is that live features need TouchDesigner open and the bridge installed.

### WebSocket with JSON, instead of a custom protocol
TouchDesigner's WebServer DAT supports it natively, and messages are easy to debug. The protocol has to handle request IDs, timeouts and reconnection itself.

### Short-lived cache for completion data
Caching for a few seconds avoids querying TouchDesigner repeatedly while typing. Suggestions can briefly lag behind changes in the network.

### Paste-in installer
The whole bridge is one script pasted into the Textport, so there are no file paths to configure. Updating the bridge means reinstalling it in each project.

### Direct code execution
Running arbitrary Python makes live coding and the REPL possible. The bridge has no authentication, so it should only be used on a trusted machine and network.

## Getting Started

Download the latest `.vsix` from the [Releases page](https://github.com/yoda7191/TDX_IDE/releases), install it via *Install from VSIX…*, paste the bridge installer script into TouchDesigner's Textport, and connect from the status bar.
""",
            "tech_stack": "TypeScript, Python, WebSockets, VS Code API",
            "tags": "Developer Tools, Creative Coding, Real-time",
            "repo_url": "https://github.com/yoda7191/TDX_IDE",
            "live_url": None,                 # <-- no "live site" button on TDX
            "image_url": "/static/tdx-demo.gif",
            "role": "Solo developer",
            "timeline": "2025 – present",
            "is_visible": True,
            "is_featured": True,
            "order_index": 1,
        },
        {
            "slug": "portfolio-website",
            "title": "Liquid Glass Portfolio",
            "summary": (
                "Liquid Glass is my portfolio website, built with FastAPI, Jinja2 and PostgreSQL, "
                "with a glass-inspired design and a Docker Compose setup."
            ),
            "details_markdown": """
## Overview

Liquid Glass is a server-rendered portfolio site with a Python backend. FastAPI serves Jinja2 templates, content is stored in PostgreSQL through async SQLAlchemy, and Alembic manages schema changes.

## Design Decisions & Tradeoffs

### Server-side rendering, instead of a JavaScript framework
A portfolio is mostly reading, so Jinja2 keeps the stack small and needs no frontend build step. Rich client-side interaction takes more manual work.

### PostgreSQL, instead of static files or SQLite
It separates content from code and reflects a typical backend setup. It also means running and backing up a database for a fairly small site.

### Async database access
SQLAlchemy with asyncpg lets the server handle other requests while waiting on the database. It adds complexity that low traffic may never repay.

### Markdown content with sanitising
Markdown is quick to write, and Bleach can strip unsafe HTML from the output. Custom formatting is limited to what the allow-list permits.

### Docker Compose with uv
The app and database start together with locked dependencies. This suits a single server, not scaling across several.
""",
            "tech_stack": "Python, FastAPI, PostgreSQL, Jinja2, CSS, Docker",
            "tags": "Full-stack, Server-rendered, Design System",
            "repo_url": "https://github.com/yoda7191/portfolio-website",
            "live_url": None,                 # see note below
            "image_url": None,
            "role": "Solo developer",
            "timeline": "2026",
            "is_visible": True,
            "is_featured": True,
            "order_index": 2,
        },
    ]

    async with Session() as session:
        for data in projects_data:
            stmt = select(Project).where(Project.slug == data["slug"])
            result = await session.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                print(f"Updating: {data['title']}")
                for key, value in data.items():
                    setattr(existing, key, value)
            else:
                print(f"Creating: {data['title']}")
                session.add(Project(**data))

        await session.commit()
        print("Seeding complete.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_projects())