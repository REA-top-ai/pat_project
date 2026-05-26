from datetime import datetime
import uuid

from sqlalchemy import create_engine, Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Session

engine = create_engine('postgresql://maxim:admin1234@localhost/personlookup')

class Base(DeclarativeBase):
    pass



class User(Base):
    __tablename__ = "users"

    id         = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    google_id  = Column(String, unique=True, nullable=False)  
    email      = Column(String, unique=True, nullable=False) 
    username   = Column(String, nullable=False)               
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<User email={self.email}>"


class Search(Base):
    __tablename__ = "searches"

    id         = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id    = Column(String, ForeignKey("users.id"), nullable=False)
    query      = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Search query={self.query!r}>"


class AISummary(Base):
    __tablename__ = "ai_summaries"

    id         = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    search_id  = Column(String, ForeignKey("searches.id"), nullable=False)
    summary    = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<AISummary summary={self.summary[:50]!r}>"


Base.metadata.create_all(engine)




def get_or_create_google_user(google_id: str, email: str, name: str) -> User:

    with Session(engine) as session:
        user = session.query(User).filter_by(google_id=google_id).first()

        if user is None:
            user = User(google_id=google_id, email=email, username=name)
            session.add(user)
            session.commit()
            session.refresh(user)

        return user


def save_search(user_id: str, query: str) -> Search:
    with Session(engine) as session:
        search = Search(user_id=user_id, query=query)
        session.add(search)
        session.commit()
        session.refresh(search)
        return search


def save_summary(search_id: str, summary_text: str) -> AISummary:
    with Session(engine) as session:
        summary = AISummary(search_id=search_id, summary=summary_text)
        session.add(summary)
        session.commit()
        session.refresh(summary)
        return summary


def get_user_history(user_id: str) -> list:

    with Session(engine) as session:
        searches = (
            session.query(Search)
            .filter_by(user_id=user_id)
            .order_by(Search.created_at.desc())
            .limit(20)
            .all()
        )

        result = []
        for s in searches:
            summary = session.query(AISummary).filter_by(search_id=s.id).first()
            result.append({
                "id":          s.id,
                "query":       s.query,
                "created_at":  s.created_at.strftime("%d.%m.%Y %H:%M"),
                "has_summary": summary is not None,
            })

        return result