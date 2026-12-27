
# --------------------------------------------------
# IMPORT REQUIRED LIBRARIES
# --------------------------------------------------

# datetime is used to work with dates and times.
from datetime import datetime, timezone

# Import SQLAlchemy column types and database constraints.
from sqlalchemy import (
    String,
    Text,
    DateTime,
    ForeignKey,
    Table,
    Column,
)

# Import Mapped and mapped_column for defining
# database columns using SQLAlchemy 2.0 syntax.
#
# Import relationship to define relationships
# between different database models.
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

# Import Base from database.py.
# Every model will inherit from this Base class.
from app.database import Base


# --------------------------------------------------
# 1. POST-TAG ASSOCIATION TABLE
# --------------------------------------------------

# This is an association table that connects posts and tags.
#
# A post can have multiple tags.
# A tag can belong to multiple posts.
#
# Therefore, we need a many-to-many relationship.
#
# This table does not need a separate Python model class.
# SQLAlchemy uses this Table object directly.

post_tags = Table(
    "post_tags",

    # Metadata inherited from our common Base class.
#     - "post_tags": Name of the table.
# - Base.metadata: Register this table in the same metadata collection.
# - Column(...): Defines the columns.
# - ForeignKey(...): Connects the columns to other tables.
# Why do we pass Base.metadata here?

# Because this table is not inheriting from Base like User and Post.

# We explicitly tell SQLAlchemy:

# "Register this association table in the same metadata collection where my other tables are registered."
    Base.metadata,

    # Foreign key referencing the posts table.
    Column(
        "post_id",
        ForeignKey("posts.id", ondelete="CASCADE"),
        primary_key=True,
    ),

    # Foreign key referencing the tags table.
    Column(
        "tag_id",
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)

# What happens internally?
# 1. Python executes models import
   
#    All your model classes and association tables are defined and registered in Base.metadata.
# 2. Python executes create_all()
   
#    SQLAlchemy reads the table definitions stored in Base.metadata.
# 3. SQLAlchemy uses the engine
   
#    bind=engine tells SQLAlchemy which database connection configuration to use.
# 4. SQLAlchemy checks existing tables
   
#    It communicates with PostgreSQL to inspect the existing database schema.
# 5. SQLAlchemy identifies missing tables
   
#    It determines which registered tables do not exist yet.
# 6. SQL statements are generated and executed
   
#    SQLAlchemy sends the required CREATE TABLE statements to PostgreSQL.
# 7. PostgreSQL creates the tables
   
#    The actual tables are now available in your blog_db database.

# --------------------------------------------------
# 2. USER MODEL
# --------------------------------------------------

# User represents the users table in PostgreSQL.
#
# Each registered user will have one record in this table.
#
# Users can create posts and comments.
class User(Base):

    # Name of the database table.
    __tablename__ = "users"

    # Primary key.
    # Uniquely identifies every user.
    # SQLAlchemy automatically generates the ID.
    # id: Mapped[int] = mapped_column(primary_key=True) creates an auto-incrementing integer primary key column named id using SQLAlchemy 2.0's type-safe syntax.
    # (Replaces the older id = Column(Integer, primary_key=True) style.)
    # SQLAlchemy automatically sets autoincrement="auto" on every mapped_column(primary_key=True)—which turns autoincrement=True ON whenever the column is a single integer primary key.
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # Stores the user's full name.
    # Maximum length is 100 characters.
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Stores the user's email address.
    #
    # unique=True prevents two users from registering
    # with the same email address.
    #
    # index=True creates an index to make email searches faster.
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    # Stores the hashed password, NOT the original password.
    #
    # Password hashing will be handled separately
    # in our authentication/security module.
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # Stores the user's role.
    #
    # Default role is "author".
    # Other possible roles can include "admin".
    role: Mapped[str] = mapped_column(
        String(20),
        default="author",
        nullable=False,
    )

    # ----------------------------------------------
    # USER RELATIONSHIPS
    # ----------------------------------------------

#   This syntax defines a one-to-many ORM relationship in SQLAlchemy 2.0, allowing a parent object (such as a User) to access and manage a list of related child objects (Post) directly in Python.
# • = relationship(...)
# 	• Unlike mapped_column(), relationship() does not create a database column. Instead, it tells SQLAlchemy how to join the two tables together in Python using the ForeignKey defined on the Post model.

# • back_populates="author"
# 	• Links both sides of the relationship together so they stay in sync in memory.
# 	• It expects the Post model to have a matching attribute named author (e.g., author: Mapped["User"] = relationship(back_populates="posts")). When you append a post to user.posts, post.author is automatically set to user.

# • cascade="all, delete-orphan"
# 	• Controls what happens to child Post records when you modify or delete the parent:
# 		• all: Propagates session actions (like db.add(user) or db.delete(user)) from the parent to its posts. Deleting a user automatically deletes all their posts.
# 		• delete-orphan: If you remove a post from the user's list (e.g., user.posts.remove(post)) so it no longer belongs to any user, SQLAlchemy automatically deletes that post from the database instead of leaving it behind with a NULL foreign key.

    posts: Mapped[list["Post"]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan",
    )

    # One user can write multiple comments.
    #
    # back_populates="user" connects this relationship
    # with the user relationship inside the Comment model.
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="user",
    )


# --------------------------------------------------
# 3. POST MODEL
# --------------------------------------------------

# Post represents the posts table in PostgreSQL.
#
# Every blog article created by an author
# will be stored as a record in this table.
class Post(Base):

    # Name of the database table.
    __tablename__ = "posts"

    # Unique ID for every blog post.
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # Foreign key connecting the post with its author.
    #
    # This references the id column of the users table.
    #
    # Example:
    # author_id = 1 means this post belongs to user ID 1.
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Stores the title of the blog post.
    # Maximum length is 200 characters.
    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    # Stores the URL-friendly version of the post title.
    #
    # Example:
    # Title: Learn Python Programming
    # Slug: learn-python-programming
    #
    # unique=True prevents duplicate slugs.
    slug: Mapped[str] = mapped_column(
        String(220),
        unique=True,
        index=True,
        nullable=False,
    )

    # Stores the complete blog article content.
    #
    # Text is suitable for long content.
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Stores the post status.
    #
    # Default status is "draft".
    # A post can later be changed to "published".
    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        nullable=False,
    )

    # Stores the publication date and time.
    #
    # datetime | None means this field can contain:
    # 1. A datetime value.
    # 2. None if the post has not been published yet.
    #
    # nullable=True allows NULL values in PostgreSQL.
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ----------------------------------------------
    # POST RELATIONSHIPS
    # ----------------------------------------------

    # Connects each post to its author.
    #
    # Each post belongs to one user.
    #
    # back_populates="posts" connects this relationship
    # with the posts relationship inside the User model.
    author: Mapped["User"] = relationship(
        back_populates="posts",
    )

    # Connects posts with tags.
    #
    # A post can have multiple tags.
    # A tag can belong to multiple posts.
    #
    # secondary=post_tags tells SQLAlchemy to use
    # the post_tags association table.
    #
    # back_populates="posts" connects this relationship
    # with the posts relationship inside the Tag model.

#     but why is the need to use the post tag association table cannot i do it like in case of one user having multiple posts?
#     You can use the same approach as User and Post, but only when the relationship is one-to-many. For Post and Tag, we need a many-to-many relationship.
#     The posts table already contains author_id.

# That means every post knows which user created it.

# We don't need another association table because the foreign key in posts is enough to establish the relationship.
# Suppose you write this:
# # Inside Post model

# tags: Mapped[list["Tag"]] = relationship(
#     back_populates="posts"
# )


# And this:
# # Inside Tag model

# posts: Mapped[list["Post"]] = relationship(
#     back_populates="tags"
# )


# You might think SQLAlchemy will automatically understand how posts and tags are connected.

# But there is a problem!But for Post and Tag, there is no foreign key in either table connecting them.
# "When connecting a Post object with Tag objects, use the post_tags table as the intermediate table."
    tags: Mapped[list["Tag"]] = relationship(
        secondary=post_tags,
        back_populates="posts",
    )

    # One post can have multiple comments.
    #
    # cascade="all, delete-orphan" means that when
    # a post is deleted, its associated comments
    # are also deleted through the ORM relationship.
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan",
    )


# --------------------------------------------------
# 4. TAG MODEL
# --------------------------------------------------

# Tag represents the tags table in PostgreSQL.
#
# Tags help categorize blog posts.
#
# Example:
# Python, FastAPI, SQLAlchemy, Technology.
class Tag(Base):

    # Name of the database table.
    __tablename__ = "tags"

    # Unique ID for every tag.
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # Stores the tag name.
    #
    # unique=True prevents duplicate tag names.
    name: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
    )

    # ----------------------------------------------
    # TAG RELATIONSHIPS
    # ----------------------------------------------

    # Connects tags with blog posts.
    #
    # A tag can be assigned to multiple posts.
    #
    # secondary=post_tags uses the association table
    # to establish the many-to-many relationship.
    #
    # back_populates="tags" connects this relationship
    # with the tags relationship inside the Post model.
    posts: Mapped[list["Post"]] = relationship(
        secondary=post_tags,
        back_populates="tags",
    )


# --------------------------------------------------
# 5. COMMENT MODEL
# --------------------------------------------------

# Comment represents the comments table in PostgreSQL.
#
# Users can write comments on blog posts.
#
# Each comment belongs to:
# 1. One blog post.
# 2. One user.
class Comment(Base):

    # Name of the database table.
    __tablename__ = "comments"

    # Unique ID for every comment.
    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    # Foreign key connecting the comment
    # to the post on which it was written.
    #
    # Example:
    # post_id = 5 means this comment belongs to post ID 5.
    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Foreign key connecting the comment
    # to the user who wrote it.
    #
    # Example:
    # user_id = 2 means this comment was written
    # by user ID 2.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Stores the actual comment text.
    # Text allows longer comment content.
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # Stores the date and time when the comment was created.
    #
    # datetime.now(timezone.utc) generates the current
    # timezone-aware UTC date and time.
    #
    # default=lambda ensures the current time is generated
    # separately whenever a new comment is inserted.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # ----------------------------------------------
    # COMMENT RELATIONSHIPS
    # ----------------------------------------------

    # Connects this comment to its blog post.
    #
    # Each comment belongs to one post.
    #
    # back_populates="comments" connects this relationship
    # with the comments relationship inside the Post model.
    post: Mapped["Post"] = relationship(
        back_populates="comments",
    )

    # Connects this comment to the user who wrote it.
    #
    # Each comment belongs to one user.
    #
    # back_populates="comments" connects this relationship
    # with the comments relationship inside the User model.
    user: Mapped["User"] = relationship(
        back_populates="comments",
    )
