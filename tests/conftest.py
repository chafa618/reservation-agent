import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.database import Base, Segment


@pytest.fixture
def test_db():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    yield db
    db.close()


@pytest.fixture
def test_segment(test_db):
    """A default Segment for use in Vehicle fixtures."""
    s = Segment(name="Plata", price_per_day=12000, description="Sedans AT")
    test_db.add(s)
    test_db.commit()
    return s
