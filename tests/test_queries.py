from sqlalchemy import ForeignKey, create_engine, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    selectinload,
)
from sqlalchemy.pool import StaticPool

from qa_toolkit import record_queries


class Base(DeclarativeBase):
    pass


class Author(Base):
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(primary_key=True)
    books: Mapped[list["Book"]] = relationship()


class Book(Base):
    __tablename__ = "books"
    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("authors.id"))


engine = create_engine("sqlite://", poolclass=StaticPool)
Base.metadata.create_all(engine)
with Session(engine) as setup:
    setup.add_all(Author(books=[Book()]) for _ in range(10))
    setup.commit()


def test_shows_one_query_per_row() -> None:
    with Session(engine) as session, record_queries(engine) as queries:
        for author in session.scalars(select(Author)):
            assert author.books
    assert len(queries) == 11
    assert "FROM books" in str(queries)


def test_confirms_the_fix() -> None:
    with Session(engine) as session, record_queries(engine) as queries:
        for author in session.scalars(select(Author).options(selectinload(Author.books))):
            assert author.books
    assert len(queries) == 2


def test_stops_recording_after_the_block() -> None:
    with record_queries(engine) as queries:
        pass
    with Session(engine) as session:
        session.scalars(select(Author)).all()
    assert queries == []
