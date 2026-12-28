
# Imports fileConfig to configure Python logging using
# the logging settings defined in alembic.ini.
from logging.config import fileConfig

# Provides functions to access environment variables.
# We use os.getenv() to read DATABASE_URL from the .env file.
import os

# Path helps us locate files and folders using their paths.
from pathlib import Path

# Alembic's context object provides access to the current
# migration environment and configuration.
from alembic import context

# load_dotenv() reads environment variables from a .env file
# and makes them available to the Python application.
from dotenv import load_dotenv

# engine_from_config() creates a SQLAlchemy database engine
# using the settings from alembic.ini.
#
# pool is used to control database connection pooling.
from sqlalchemy import engine_from_config, pool


# ---------------------------------------------------------
# 1. LOAD ENVIRONMENT VARIABLES
# ---------------------------------------------------------

# __file__ represents the location of this env.py file.
#
# resolve() converts the file path into an absolute path.
#
# parents[0] = backend/migrations
# parents[1] = backend
# parents[2] = blog_publishing_platform (project root)
#
# Therefore, project_root points to the main project folder.
project_root = Path(__file__).resolve().parents[2]

# Load environment variables from the project's root .env file.
#
# For example:
# blog_publishing_platform/.env
#
# This must happen BEFORE importing application modules
# because Pydantic Settings may read environment variables
# immediately when the settings object is created.
load_dotenv(project_root / ".env")


# ---------------------------------------------------------
# 2. IMPORT SQLALCHEMY MODELS AND BASE
# ---------------------------------------------------------

# Import all SQLAlchemy models.
#
# This makes sure that model classes such as User, Post,
# Comment, Tag, etc. are registered with SQLAlchemy's metadata.
#
# noqa: F401 tells code-quality tools that this import is
# intentional even though models is not directly referenced.
from app import models  # noqa: F401

# Import Base from database.py.
#
# All SQLAlchemy models inherit from this Base class.
#
# Base.metadata stores information about the tables,
# columns, relationships, and constraints defined in models.
from app.database import Base


# ---------------------------------------------------------
# 3. LOAD ALEMBIC CONFIGURATION
# ---------------------------------------------------------

# context.config gives us access to the Alembic configuration
# loaded from backend/alembic.ini.
config = context.config


# ---------------------------------------------------------
# 4. CONFIGURE DATABASE CONNECTION URL
# ---------------------------------------------------------

# Read DATABASE_URL from the environment variables.
#
# Example:
# DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/blog_platform
database_url = os.getenv("DATABASE_URL")

# Check whether DATABASE_URL was successfully loaded.
if database_url:

    # Replace % with %% because Alembic uses ConfigParser,
    # where % has special meaning for string interpolation.
    #
    # Then set the actual PostgreSQL connection URL
    # in Alembic's configuration.
    #
    # This overrides the placeholder URL in alembic.ini.
    config.set_main_option(
        "sqlalchemy.url",
        database_url.replace("%", "%%")
    )


# ---------------------------------------------------------
# 5. CONFIGURE LOGGING
# ---------------------------------------------------------

# Check whether an Alembic configuration file exists.
if config.config_file_name is not None:

    # Read logging configuration from alembic.ini.
    #
    # This configures how Alembic displays information,
    # warnings, and errors in the terminal.
    fileConfig(config.config_file_name)


# ---------------------------------------------------------
# 6. CONNECT ALEMBIC WITH SQLALCHEMY MODELS
# ---------------------------------------------------------

# target_metadata tells Alembic where to find
# the structure of our SQLAlchemy database models.
#
# Base.metadata contains information about all registered
# tables, columns, constraints, and other schema details.
#
# Alembic uses this metadata during autogeneration
# to compare models with the actual PostgreSQL database.
target_metadata = Base.metadata


# ---------------------------------------------------------
# 7. OFFLINE MIGRATION MODE
# ---------------------------------------------------------

# This function runs when Alembic is executed in offline mode.
#
# Offline mode generates SQL migration statements using
# the database URL without establishing a live connection.
def run_migrations_offline() -> None:

    # Get the PostgreSQL connection URL from Alembic config.
    url = config.get_main_option("sqlalchemy.url")

    # Configure Alembic's migration context.
    context.configure(
        # Database connection URL.
        url=url,

        # SQLAlchemy models metadata.
        # Alembic uses this to identify the intended schema.
        target_metadata=target_metadata,

        # Convert Python values into literal SQL values.
        literal_binds=True,

        # Use named parameters when generating SQL.
        dialect_opts={"paramstyle": "named"},

        # Compare column types between models and database.
        # Helps detect changes such as String(100) to String(255).
        compare_type=True,
    )

    # Begin a migration transaction.
    with context.begin_transaction():

        # Execute the migration operations.
        context.run_migrations()


# ---------------------------------------------------------
# 8. ONLINE MIGRATION MODE
# ---------------------------------------------------------

# This function runs when Alembic is executed normally.
#
# Online mode establishes an actual database connection
# and applies migrations directly to PostgreSQL.
def run_migrations_online() -> None:

    # Create a SQLAlchemy engine using the configuration
    # loaded from alembic.ini.
    connectable = engine_from_config(

        # Get the database configuration section from Alembic.
        config.get_section(config.config_ini_section, {}),

        # Only use configuration entries beginning with
        # "sqlalchemy." such as sqlalchemy.url.
        prefix="sqlalchemy.",

        # NullPool means SQLAlchemy does not maintain
        # a persistent pool of database connections.
        poolclass=pool.NullPool,
    )

    # Establish a connection to PostgreSQL.
    #
    # The 'with' statement ensures the connection is
    # properly closed when the block finishes.
    with connectable.connect() as connection:

        # Configure Alembic to use the active database connection.
        context.configure(

            # Actual PostgreSQL connection.
            connection=connection,

            # Metadata of our SQLAlchemy models.
            target_metadata=target_metadata,

            # Detect changes in database column types.
            compare_type=True,
        )

        # Begin a database transaction.
        with context.begin_transaction():

            # Execute the migration operations.
            #
            # Alembic reads the migration revision files
            # from migrations/versions/ and applies the
            # required upgrade or downgrade operations.
            context.run_migrations()


# ---------------------------------------------------------
# 9. SELECT MIGRATION MODE
# ---------------------------------------------------------

# Check which migration mode Alembic is running in.
if context.is_offline_mode():

    # If offline mode is enabled, generate SQL without
    # opening a live database connection.
    run_migrations_offline()

else:

    # Otherwise, establish a real database connection
    # and execute the migrations.
    run_migrations_online()
