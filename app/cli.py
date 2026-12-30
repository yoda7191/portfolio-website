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
            "subtitle": "A VS Code extension that talks to your running TouchDesigner project",
            "summary": (
                "Write TouchDesigner Python and GLSL in VS Code while the project runs. "
                "Autocomplete lists the operators and parameters that actually exist, "
                "a shortcut runs your code in TouchDesigner, and shaders reload when "
                "you save."
            ),
            "details_markdown": """
## The problem

TouchDesigner projects are visual networks, but much of their logic is Python and GLSL written in small built-in text editors. A general-purpose editor is more comfortable, but it knows nothing about the project: which operators exist, what their parameters are called, or whether a shader compiled.

TDX IDE closes that gap by connecting VS Code to the project while it runs.

## What it does

- **Completes from the live project.** Typing `op('` lists the real operators, and `.par.` lists their real parameters, including custom ones.
- **Runs code in place.** `Ctrl/Cmd + Enter` sends a selection to TouchDesigner and brings the output or traceback back to VS Code. There is also an interactive console.
- **Reloads shaders on save.** Saving a GLSL file recompiles the operators that use it.
- **Edits parameters from the sidebar.** Sliders, toggles and menus change values in the running project.
- **Moves scripts into files.** The scripts and shaders inside a component can be exported to a folder and kept in sync, so they can be tracked in Git.

## How it works

There are two parts: a TypeScript extension in VS Code and a Python bridge inside TouchDesigner. They exchange JSON messages over a WebSocket. Each request carries an ID so replies can be matched to it, and the extension handles timeouts and reconnects by itself when TouchDesigner restarts.

## Testing and releases

The bridge has 17 automated tests that run against a simulated TouchDesigner environment, so they don't need the application installed. Pushing a version tag makes GitHub Actions build the extension and publish it as a release.

## Try it

Download the `.vsix` file from the [Releases page](https://github.com/yoda7191/TDX_IDE/releases) and choose *Install from VSIX* in VS Code. Then copy the bridge installer from the status bar menu, paste it into TouchDesigner's Textport, and connect.
""",
            "design_decisions_markdown": """
### Ask the running project, don't parse files
Operators and parameters can be created while a project runs, so the running project is the only reliable source. The cost is that live features need TouchDesigner open with the bridge installed.

### JSON over WebSocket
TouchDesigner has a built-in WebSocket server, so the bridge needs no extra packages and messages are easy to read when debugging. In return, I had to write the request matching, timeouts and reconnection myself.

### A four-second cache
Completions are cached for four seconds so that typing doesn't flood TouchDesigner with requests. A newly created operator can take that long to appear.

### One script to install
The bridge is a single script pasted into TouchDesigner's Textport, with no file paths to set up. The downside is that it has to be reinstalled in each project to update it.

### Known limitation: no authentication
The bridge runs any Python it receives, which is what makes live coding possible. It doesn't check who is connecting, so it should only be used on a trusted machine and network.
""",
            "tech_stack": "TypeScript, Python, WebSockets, VS Code API",
            "tags": "Developer Tools, Creative Coding, Real-time",
            "repo_url": "https://github.com/yoda7191/TDX_IDE",
            "live_url": None,
            "image_url": "/static/tdx-demo.mp4",
            "role": "Solo developer",
            "timeline": "2026 – present",
            "is_visible": True,
            "is_featured": True,
            "order_index": 1,
        },
        {
            "slug": "portfolio-website",
            "title": "Portfolio website",
            "subtitle": "The site you are looking at",
            "summary": (
                "This website: a server-rendered FastAPI app with content in PostgreSQL, "
                "tests that run against a real database, and very little JavaScript."
            ),
            "details_markdown": """
## Overview

This is the site you are reading. It is a small but complete backend project: async database access, schema migrations, sanitised content and tests, without a frontend framework.

## How it works

FastAPI handles each request, loads the projects from PostgreSQL through async SQLAlchemy, and renders the page with Jinja2. Project write-ups are stored as Markdown, converted to HTML when the page is requested, and passed through an allow-list that removes unsafe tags. Alembic manages changes to the database schema.
""",
            "design_decisions_markdown": """
### FastAPI instead of Flask or Django
FastAPI is built around async, and its dependency injection lets the tests swap in a temporary database without changing the app. Django includes an admin panel, forms and user accounts that this site doesn't need.

### Server-rendered pages, very little JavaScript
Visitors come here to read, so the server sends finished HTML and there is no frontend build step. Two small scripts add the magnifying glass and the wires between technologies and projects. The pages still work without them.

### PostgreSQL for a handful of projects
Static files would be enough for a site this size. I chose PostgreSQL because it reflects a typical backend setup, and it lets me publish or hide a project without touching the templates. The price is a database to run and back up.

### Async database access
The server can handle other requests while it waits for the database. The cost is extra complexity that a low-traffic portfolio may never repay.

### Tests against a real database
The tests start a temporary PostgreSQL container instead of mocking the database. They are slower to start, but they catch problems a mock would hide, such as constraint and type errors. They also check that hidden projects can't be reached by guessing the URL.

### A magnifying glass drawn with WebGL
CSS can blur what is behind an element, but bending it isn't supported in every browser. The glass on the home page is a small WebGL shader that uses the demo recording as its image. If WebGL isn't available, visitors get the plain video.
""",
            "tech_stack": "Python, FastAPI, PostgreSQL, Jinja2, JavaScript, WebGL, Docker",
            "tags": "Backend, Server-rendered, WebGL",
            "repo_url": "https://github.com/yoda7191/portfolio-website",
            "live_url": None,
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