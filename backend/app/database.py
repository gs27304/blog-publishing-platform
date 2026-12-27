# Import create_engine to establish a connection between
# our Python application and the PostgreSQL database.
from sqlalchemy import create_engine

# Import DeclarativeBase to create a base class
# that all our SQLAlchemy database models will inherit from.
# Import sessionmaker to create database sessions.
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Import settings from our configuration file.
# This contains our database URL and other application settings.
from app.core.config import settings


# --------------------------------------------------
# 1. CREATE DATABASE ENGINE
# --------------------------------------------------

# create_engine() establishes the connection configuration
# between our FastAPI application and PostgreSQL database.
engine = create_engine(
    settings.database_url,  # PostgreSQL database connection URL from config.py

    # Checks whether the database connection is still alive
    # before using it. If the connection is disconnected,
    # SQLAlchemy tries to handle the stale connection.
    pool_pre_ping=True
)


# --------------------------------------------------
# 2. CREATE DATABASE SESSION FACTORY
# --------------------------------------------------

# sessionmaker() creates a factory that will generate
# new database sessions whenever we need to interact
# with the PostgreSQL database.


# difference between db.commit(), flush, refresh ?

# db.flush() sends your SQL changes to the database temporarily (inside an open transaction), db.commit() saves those changes permanently, and db.refresh(obj) reloads the latest values (like an auto-generated id or timestamp) from the database back into your Python object.
SessionLocal = sessionmaker(
    bind=engine,  # Connect every session to our database engine.

    # Prevent SQLAlchemy from automatically sending pending
    # changes to the database before certain queries.
    autoflush=False,

    # We will manually control transactions using commit().
    autocommit=False
)


# --------------------------------------------------
# 3. CREATE BASE CLASS FOR DATABASE MODELS
# --------------------------------------------------

# Every SQLAlchemy model (User, Blog, Post, etc.)
# will inherit from this Base class.
#
# DeclarativeBase provides the functionality needed
# to define Python classes that represent database tables.
# SQLAlchemy does several things behind the scenes:
# 1. Creates your Base class.
# 2. Provides it with SQLAlchemy's declarative mapping functionality.
# 3. Creates or associates a MetaData object with it.
# 4. Makes that metadata available through Base.metadata.
class Base(DeclarativeBase):
    pass  # No additional functionality is required here.


# --------------------------------------------------
# 4. DATABASE SESSION DEPENDENCY
# --------------------------------------------------

# This function provides a database session to our
# FastAPI endpoints whenever they need database access.
def get_db():

    # Create a new database session using SessionLocal.
    db = SessionLocal()

    try:
        # yield sends the database session to the FastAPI endpoint.
        # The endpoint can now use this session to perform
        # database operations such as SELECT, INSERT, UPDATE, DELETE.
        yield db

    finally:
        # This block executes after the endpoint finishes,
        # even if an error occurs.
        #
        # Close the database session to release resources
        # and return the connection to the connection pool.
        db.close()