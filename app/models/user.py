"""
User model representing MovieLens users.

Schema from u.user:
user id | age | gender | occupation | zip code
"""
from sqlalchemy import Column, Integer, String, Index
from app.core.database import Base


class User(Base):
    """
    MovieLens user information.
    
    Fields:
    - id: User ID (1-943 in MovieLens 100K)
    - age: User's age
    - gender: M or F
    - occupation: User's occupation (student, engineer, etc.)
    - zip_code: User's zip code
    """
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    age = Column(Integer, nullable=False)
    gender = Column(String(1), nullable=False)
    occupation = Column(String(50), nullable=False)
    zip_code = Column(String(10), nullable=False)
    
    # Indexes for common queries
    __table_args__ = (
        Index('ix_users_occupation', 'occupation'),
        Index('ix_users_age', 'age'),
    )
    
    def __repr__(self):
        return f"<User(id={self.id}, age={self.age}, gender={self.gender})>"
