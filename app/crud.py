from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Project


async def get_visible_projects(
    db: AsyncSession,
    limit: int | None = None,
    featured_only: bool = False,
) -> list[Project]:
    stmt = select(Project).where(Project.is_visible.is_(True))

    if featured_only:
        stmt = stmt.where(Project.is_featured.is_(True))

    stmt = stmt.order_by(Project.order_index.asc(), Project.created_at.desc())

    if limit is not None:
        stmt = stmt.limit(limit)

    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_visible_project_by_slug(db: AsyncSession, slug: str) -> Project | None:
    stmt = select(Project).where(
        Project.slug == slug,
        Project.is_visible.is_(True),
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
