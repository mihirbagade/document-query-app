from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Profile, utc_now
from app.schemas import ProfileIn

FIELDS = ("goal", "field", "level", "location", "weekly_hours")


async def get_profile(session: AsyncSession, user_id: int) -> Profile:
    # A user with no profile yet gets an empty one, so the client needs no special case.
    return await session.get(Profile, user_id) or Profile(user_id=user_id)


async def save_profile(session: AsyncSession, user_id: int, data: ProfileIn) -> Profile:
    profile = await session.get(Profile, user_id)
    if profile is None:
        profile = Profile(user_id=user_id)
        session.add(profile)
    for field in FIELDS:
        # Blank text means "not set".
        value = getattr(data, field)
        setattr(profile, field, value or None)
    profile.updated_at = utc_now()
    await session.commit()
    return profile


def as_dict(profile: Profile | None) -> dict:
    """The filled-in fields, for the agent. Empty when the user has told us nothing."""
    if profile is None:
        return {}
    return {field: getattr(profile, field) for field in FIELDS if getattr(profile, field)}
