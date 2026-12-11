import os
from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    JSON,
    ForeignKey,
    DateTime,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import declarative_base, Session, relationship

Base = declarative_base()
engine = create_engine(
    os.getenv("DATABASE_URL", "sqlite:///agentops.db"), pool_pre_ping=True
)


def now():
    return datetime.now(timezone.utc)


def stamp():
    return Column(DateTime(timezone=True), default=now)


def key():
    return Column(Integer, primary_key=True)


def ref(table):
    return Column(ForeignKey(table + ".id"), nullable=False, index=True)


def session():
    with Session(engine, expire_on_commit=False) as s:
        yield s


class User(Base):
    __tablename__ = "users"
    id = key()
    name = Column(String, unique=True, nullable=False)
    password = Column(String)
    token = Column(String, unique=True)
    expires = Column(Integer)
    created = stamp()


class Repo(Base):
    __tablename__ = "repos"
    id = key()
    slug = Column(String, unique=True, nullable=False)


class Review(Base):
    __tablename__ = "reviews"
    id = key()
    owner = ref("users")
    repo = Column(ForeignKey("repos.id"))
    name = Column(String)
    created = stamp()
    completed = stamp()
    info = Column(JSON)
    findings = relationship(
        "Finding", cascade="all,delete-orphan", lazy="selectin", order_by="Finding.id"
    )
    events = relationship("Event", cascade="all,delete-orphan")


class Finding(Base):
    __tablename__ = "findings"
    id = key()
    review = ref("reviews")
    fingerprint = Column(String)
    status = Column(String, default="Pending")
    data = Column(JSON)
    __table_args__ = (UniqueConstraint("review", "fingerprint"),)


class Event(Base):
    __tablename__ = "events"
    id = key()
    review = ref("reviews")
    actor = ref("users")
    action = Column(String)
    created = stamp()


class Evaluation(Base):
    __tablename__ = "evaluations"
    id = key()
    version = Column(String)
    model = Column(String)
    metrics = Column(JSON)
    created = stamp()
