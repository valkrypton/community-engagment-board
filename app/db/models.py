from datetime import datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class PostSource(PyEnum):
    REDDIT = "reddit"
    GITHUB = "github"


class PostStatus(PyEnum):
    OPEN = "open"
    CLAIMED = "claimed"
    CONTRIBUTED = "contributed"


class ServiceLine(PyEnum):
    DATA_ENGINEERING = "Data Engineering"
    DATA_INTELLIGENCE = "Data Intelligence"
    DATA_GOVERNANCE = "Data Governance"
    OPEN_SOURCE = "Open Source"
    AI_INNOVATION = "AI & Innovation"


class PostType(PyEnum):
    POST = "post"
    ISSUE = "issue"
    DISCUSSION = "discussion"


class SortOption(PyEnum):
    RECENCY = "recency"
    UPVOTES = "upvotes"
    ENGAGEMENT = "engagement"


class Community(Base):
    __tablename__ = "communities"
    __table_args__ = (
        UniqueConstraint("source", "name", name="uq_community_source_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source: Mapped[PostSource] = mapped_column(Enum(PostSource), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)  # subreddit name or "owner/repo"
    service_line: Mapped[ServiceLine] = mapped_column(Enum(ServiceLine), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    external_id: Mapped[str] = mapped_column(String, unique=True, nullable=False)  # "{source}:{native_id}" for dedup
    community_id: Mapped[int] = mapped_column(ForeignKey("communities.id"), nullable=False)
    type: Mapped[PostType] = mapped_column(Enum(PostType), nullable=False)

    title: Mapped[str] = mapped_column(String, nullable=False)
    body_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String, nullable=False)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    upvotes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comment_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # activity tracking
    status: Mapped[PostStatus] = mapped_column(Enum(PostStatus), default=PostStatus.OPEN, nullable=False)
    claimed_by: Mapped[str | None] = mapped_column(String, nullable=True)
    dev_comments_added: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    community: Mapped["Community"] = relationship()
