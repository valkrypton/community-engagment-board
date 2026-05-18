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
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class PostSource(PyEnum):
    REDDIT = "reddit"
    GITHUB = "github"


class PostType(PyEnum):
    POST = "post"
    ISSUE = "issue"
    DISCUSSION = "discussion"



class ServiceLine(Base):
    __tablename__ = "service_lines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    reddit_communities: Mapped[list["RedditCommunity"]] = relationship(back_populates="service_line")
    github_communities: Mapped[list["GithubCommunity"]] = relationship(back_populates="service_line")
    posts: Mapped[list["Post"]] = relationship(back_populates="service_line")


class RedditCommunity(Base):
    __tablename__ = "reddit_communities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subreddit: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    service_line_id: Mapped[int] = mapped_column(ForeignKey("service_lines.id"), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    service_line: Mapped["ServiceLine"] = relationship(back_populates="reddit_communities")
    posts: Mapped[list["Post"]] = relationship(back_populates="reddit_community")


class GithubCommunity(Base):
    __tablename__ = "github_communities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repo: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    service_line_id: Mapped[int] = mapped_column(ForeignKey("service_lines.id"), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    added_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    service_line: Mapped["ServiceLine"] = relationship(back_populates="github_communities")
    posts: Mapped[list["Post"]] = relationship(back_populates="github_community")


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[str] = mapped_column(String, primary_key=True)  # "{source}:{external_id}"
    source: Mapped[PostSource] = mapped_column(Enum(PostSource), nullable=False)
    type: Mapped[PostType] = mapped_column(Enum(PostType), nullable=False)
    service_line_id: Mapped[int] = mapped_column(ForeignKey("service_lines.id"), nullable=False)

    # FK to the relevant community — one will be null
    reddit_community_id: Mapped[int | None] = mapped_column(ForeignKey("reddit_communities.id"), nullable=True)
    github_community_id: Mapped[int | None] = mapped_column(ForeignKey("github_communities.id"), nullable=True)

    title: Mapped[str] = mapped_column(String, nullable=False)
    body_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    url: Mapped[str] = mapped_column(String, nullable=False)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    upvotes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)   # raw source score (reddit upvotes / github reactions)
    comment_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)     # computed 0-100 ranking score
    llm_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    service_line: Mapped["ServiceLine"] = relationship(back_populates="posts")
    reddit_community: Mapped["RedditCommunity | None"] = relationship(back_populates="posts")
    github_community: Mapped["GithubCommunity | None"] = relationship(back_populates="posts")
