from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project
from app.utils import generate_slug


async def test_home_returns_200(client: AsyncClient) -> None:
    resp = await client.get("/")
    assert resp.status_code == 200
    assert "Building Digital Depth" in resp.text


async def test_projects_page_returns_200(client: AsyncClient) -> None:
    resp = await client.get("/projects")
    assert resp.status_code == 200


async def test_about_returns_200(client: AsyncClient) -> None:
    resp = await client.get("/about")
    assert resp.status_code == 200


async def test_robots_txt(client: AsyncClient) -> None:
    resp = await client.get("/robots.txt")
    assert resp.status_code == 200
    assert "User-agent" in resp.text


async def test_hidden_project_not_listed(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    project = Project(
        slug=generate_slug("Hidden Project"),
        title="Hidden Project",
        summary="Should not appear.",
        tech_stack="Python",
        is_visible=False,
    )
    db_session.add(project)
    await db_session.commit()

    resp = await client.get("/projects")
    assert "Hidden Project" not in resp.text


async def test_visible_project_appears(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    project = Project(
        slug=generate_slug("Visible Project"),
        title="Visible Project",
        summary="Should appear.",
        tech_stack="Python, FastAPI",
        is_visible=True,
    )
    db_session.add(project)
    await db_session.commit()

    resp = await client.get("/projects")
    assert "Visible Project" in resp.text


async def test_project_detail_by_slug(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    project = Project(
        slug="test-project",
        title="Test Project",
        summary="A test.",
        details_markdown="## Hello\nWorld",
        tech_stack="Python",
        is_visible=True,
    )
    db_session.add(project)
    await db_session.commit()

    resp = await client.get("/projects/test-project")
    assert resp.status_code == 200
    assert "Test Project" in resp.text
    assert "Hello" in resp.text  # rendered markdown


async def test_project_detail_404_for_hidden(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    project = Project(
        slug="secret-project",
        title="Secret",
        summary="Hidden.",
        tech_stack="Python",
        is_visible=False,
    )
    db_session.add(project)
    await db_session.commit()

    resp = await client.get("/projects/secret-project")
    assert resp.status_code == 404


async def test_design_decisions_shown_under_project_card(
        client: AsyncClient,
        db_session: AsyncSession,
) -> None:
    project = Project(
        slug="with-decisions",
        title="With Decisions",
        summary="A test.",
        design_decisions_markdown="### Why Postgres\nBecause.",
        tech_stack="Python",
        is_visible=True,
    )
    db_session.add(project)
    await db_session.commit()

    for url in ("/", "/projects", "/projects/with-decisions"):
        resp = await client.get(url)
        assert "Why Postgres" in resp.text