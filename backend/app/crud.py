
# ==================================================
# IMPORT REQUIRED LIBRARIES
# ==================================================

# datetime and timezone are used when publishing posts
# and recording the creation time of comments.
from datetime import datetime, timezone

# re is used to generate URL-friendly slugs.
import re

# select is used to write SELECT queries.
# func is used for SQL functions such as LOWER().
# if we are already using sql alchemy then what is the need for select and func keywords
# Python itself doesn't know how to write a database query unless you import select from SQLAlchemy:
from sqlalchemy import select, func

# Session represents an active SQLAlchemy database session.
#
# selectinload loads related objects efficiently,
# especially when retrieving multiple posts with tags.
from sqlalchemy.orm import Session, selectinload

# IntegrityError occurs when a database constraint
# is violated, such as inserting a duplicate email.
from sqlalchemy.exc import IntegrityError

# Import SQLAlchemy models.
# These classes represent our PostgreSQL tables.
from app.models import User, Post, Tag, Comment

# Import Pydantic schemas.
# These validate incoming data from API requests.
from app.schemas import UserCreate, PostCreate, PostUpdate

# Import password hashing function.
# This function must hash the original password
# before it is saved in the database.
from app.security import hash_password, verify_password




def authenticate_user(
    db: Session,
    email: str,
    password: str
):
    # Find user by email.
    user = get_user_by_email(db, email)
# Check whether user exists.
    if user is None:
        return None
# Verify entered password against stored hash.
    if not verify_password(password, user.password_hash):
        return None
# Return authenticated user.
    return user



# ==================================================
# 1. USER REGISTRATION 
# ==================================================

# This function registers a new user.
#
# db   = database session
# data = validated user registration data
#
# data contains:
# name, email, password
#
# Returns:
# The newly created SQLAlchemy User object.
def register_user(db: Session, data: UserCreate):

    # Normalize the email address.
    # strip() removes unnecessary spaces.
    # lower() converts it to lowercase.
    #
    # This helps avoid registrations such as:
    # Gajendra@example.com
    # gajendra@example.com
    email = str(data.email).strip().lower()

    # Check whether this email is already registered.
    #
    # select(User) creates a SELECT query for the User table.
    #
    # func.lower(User.email) converts the stored email
    # to lowercase before comparing it.


# What Happens Without db.scalar()?

# If you use db.execute(...) instead, SQLAlchemy wraps the result in a Row tuple—like (User(id=1, email='a@b.com'),):
# • With db.execute(stmt).first(): You get (User(...),), so accessing existing_user.email crashes unless you write existing_user[0].email.
# • With db.scalar(stmt): SQLAlchemy automatically grabs the first item of the first row, giving you the clean User object (or None) right away so if existing_user: and existing_user.email work directly.

    existing_user = db.scalar(
        select(User).where(
            func.lower(User.email) == email
        )
    )

    # If a user already exists with this email,
    # stop the registration process.
    if existing_user:
        raise ValueError("Email is already registered")

    # Create a new SQLAlchemy User object.
    #
    # User(...) creates a Python object representing
    # a new row in the users database table.
    user = User(
        name=data.name.strip(),

        # Store the normalized email.
        email=email,

        # NEVER store the original password.
        # hash_password() converts it into a secure hash.
        password_hash=hash_password(data.password),
    )

    # Add the newly created User object to the session.
    #
    # At this point, it is pending insertion.
    # It has not necessarily been saved to PostgreSQL yet.
    db.add(user)

    try:
        # Commit the transaction.
        # This sends the INSERT operation to PostgreSQL.
        db.commit()

    except IntegrityError:

        # Roll back the failed transaction.
        # This is important because the database session
        # cannot continue normally after an integrity error
        # until it has been rolled back.
        db.rollback()

        # Another request may have registered the same email
        # between our duplicate check and database insertion.
        raise ValueError("Email is already registered")

    # Refresh the object using the database record.
    #
    # This is useful for retrieving database-generated values,
    # such as the automatically generated user ID.
    db.refresh(user)

    # Return the newly created User object.
    return user


# ==================================================
# 2. GET USER BY EMAIL
# ==================================================

# Retrieves a user using their email address.
#
# This function can be used during login.
#
# Returns:
# User object if found, otherwise None.
def get_user_by_email(db: Session, email: str):

    # Normalize the email before searching.
    normalized_email = email.strip().lower()

    # Execute the SELECT query and return
    # the first matching User object.
    return db.scalar(
        select(User).where(
            func.lower(User.email) == normalized_email
        )
    )


# ==================================================
# 3. SLUG GENERATION
# ==================================================

# A slug is a URL-friendly version of a blog title.
#
# Example:
# Title: Learn Python Programming
# Slug: learn-python-programming
#
# We also check whether the generated slug
# already exists in the posts table.
#
# exclude_post_id is used when updating a post.
# It prevents the current post from conflicting with itself.
def unique_slug(
    db: Session,
    title: str,
    exclude_post_id: int | None = None
):

    # Convert the title into lowercase.
    #
    # Replace sequences of characters that are not
    # English letters or numbers with a hyphen.
    #
    # Remove hyphens from the beginning and end.
    base_slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        title.lower()
    ).strip("-")

    # If the title contains no usable English letters
    # or numbers, use "post" as the default slug.
    if not base_slug:
        base_slug = "post"

    # Initially, use the original generated slug.
    slug = base_slug

    # Start numbering duplicate slugs from 2.
    counter = 2

    # Keep checking until we find an available slug.
    while True:

        # Search for an existing post with this slug.
        query = select(Post.id).where(
            Post.slug == slug
        )

        # When updating a post, ignore its own ID.
        # Otherwise, the current post would always
        # appear to be using its own slug.
        if exclude_post_id is not None:
            query = query.where(
                Post.id != exclude_post_id
            )

        # Execute the query.
        existing_id = db.scalar(query)

        # If no matching post exists, this slug is available.
        if existing_id is None:
            return slug

        # If the slug already exists, generate another one.
        #
        # Example:
        # learn-python
        # learn-python-2
        # learn-python-3
        slug = f"{base_slug}-{counter}"

        # Increase the counter for the next attempt.
        counter += 1


# ==================================================
# 4. GET OR CREATE TAGS
# ==================================================

# This function finds existing tags or creates new ones.
#
# Example input:
# ["python", "fastapi", "backend"]
#
# It returns a list of SQLAlchemy Tag objects.
#
# We need this function because Post and Tag
# have a many-to-many relationship.
#
# The post_tags association table connects them.
def get_or_create_tags(
    db: Session,
    tag_names: list[str]
):

    # Remove unnecessary spaces, convert names to lowercase,
    # and remove duplicate tag names.
    #
    # dict.fromkeys() preserves the original order
    # while removing duplicates.
    normalized_names = list(
        dict.fromkeys(
            name.strip().lower()
            for name in tag_names
            if name and name.strip()
        )
    )

    # If the user did not provide any tags,
    # return an empty list.
    if not normalized_names:
        return []

    # Tag names must fit the String(50) database column.
    if any(len(name) > 50 for name in normalized_names):
        raise ValueError("Tag names cannot exceed 50 characters")

    # Search for tags that already exist in PostgreSQL.
    #
    # func.lower() makes this lookup case-insensitive.
    existing_tags = db.scalars(
        select(Tag).where(
            func.lower(Tag.name).in_(normalized_names)
        )
    ).all()

    # Create a dictionary for quick tag lookup.
    #
    # Example:
    # {
    #     "python": Tag object,
    #     "fastapi": Tag object
    # }
    tags_by_name = {
        tag.name.lower(): tag
        for tag in existing_tags
    }

    # Loop through each requested tag name.
    for name in normalized_names:

        # If the tag does not exist, create a new Tag object.
        if name not in tags_by_name:

            new_tag = Tag(
                name=name
            )

            # Add the new tag to the SQLAlchemy session.
            db.add(new_tag)

            # Store the new object in our dictionary.
            tags_by_name[name] = new_tag

    # Flush sends pending INSERT statements to the database
    # without committing the complete transaction.
    #
    # This makes newly created tags available for use
    # in the post_tags association table.
    db.flush()

    # Return the tags in the same order as requested.
    return [
        tags_by_name[name]
        for name in normalized_names
    ]


# ==================================================
# 5. CREATE A BLOG POST
# ==================================================

# Creates a new blog post for an authenticated author.
#
# db     = database session
# data   = validated PostCreate schema
# author = currently authenticated User object
#
# Notice:
# We get author_id from author.id.
# The frontend is not allowed to choose the author.
def create_post(
    db: Session,
    data: PostCreate,
    author: User
):

    # Remove unnecessary spaces from the title.
    title = data.title.strip()

    # Do not allow a blank title.
    if not title:
        raise ValueError("Post title cannot be empty")

    try:

        # Find existing tags or create missing tags.
        #
        # Returns SQLAlchemy Tag objects.
        tags = get_or_create_tags(
            db,
            data.tags
        )

        # Create a new SQLAlchemy Post object.
        post = Post(

            # Take the author ID from the authenticated user.
            # This prevents users from selecting another author.
            author_id=author.id,

            # Store the post title.
            title=title,

            # Generate a unique URL-friendly slug.
            slug=unique_slug(db, title),

            # Store the blog content.
            content=data.content,

            # New posts always start as drafts.
            # The user cannot directly decide this through
            # the PostCreate schema.
            status="draft",

            # A draft does not have a publication date.
            published_at=None,
        )

        # Connect the post with its Tag objects.
        #
        # SQLAlchemy uses the post_tags association table
        # to store the many-to-many relationships.
        post.tags = tags

        # Add the new Post object to the session.
        db.add(post)

        # Save the post and its tag relationships.
        db.commit()

        # Refresh the Post object from PostgreSQL.
        db.refresh(post)

    except Exception:

        # Roll back all pending database changes
        # if something goes wrong.
        db.rollback()

        # Pass the original error to the calling function.
        raise

    # Retrieve the newly created post with its related tags.
    return get_post_by_id(db, post.id)


# ==================================================
# 6. GET A POST BY ID
# ==================================================

# Retrieves one post using its primary key.
#
# Returns:
# Post object if found, otherwise None.
def get_post_by_id(
    db: Session,
    post_id: int
):

    # Build a SELECT query for the Post table.
    #
    # selectinload(Post.tags) loads related tags efficiently.
    # selectinload(Post.author) loads the author efficiently.
    query = (
        select(Post)
        .options(
            selectinload(Post.tags),
            selectinload(Post.author),
        )
        .where(Post.id == post_id)
    )

    # Execute the query and return the matching Post object.
    return db.scalar(query)


# ==================================================
# 7. GET ALL PUBLISHED POSTS
# ==================================================

# Retrieves published blog posts with pagination.
#
# offset = number of posts to skip.
# limit  = maximum number of posts to retrieve.
#
# Example:
# offset=0, limit=10 -> first 10 posts
# offset=10, limit=10 -> next 10 posts
def list_published_posts(
    db: Session,
    offset: int = 0,
    limit: int = 10
):

    # Create a SELECT query for published posts.
    query = (
        select(Post)

        # Load tags and authors efficiently.
        .options(
            selectinload(Post.tags),
            selectinload(Post.author),
        )

        # Only retrieve posts whose status is published.
        .where(
            Post.status == "published"
        )

        # Show the newest published posts first.
        # nullslast() puts posts without a publication date last.
        .order_by(
            Post.published_at.desc().nullslast(),
            Post.id.desc()
        )

        # Skip the number of records specified by offset.
        .offset(offset)

        # Retrieve only the number of records specified by limit.
        .limit(limit)
    )

    # Execute the query.
    #
    # scalars() extracts Post objects from the query result.
    # all() retrieves all matching objects as a list.
    return list(
        db.scalars(query).all()
    )


# ==================================================
# 8. GET POSTS CREATED BY A PARTICULAR AUTHOR
# ==================================================

# Retrieves posts belonging to a particular author.
#
# This function can be used for an author's dashboard.
#
# Unlike list_published_posts(), this function does not
# filter by status. It can retrieve both drafts and
# published posts.
def list_author_posts(
    db: Session,
    author_id: int,
    offset: int = 0,
    limit: int = 10
):

    # Select posts whose author_id matches the given ID.
    query = (
        select(Post)
        .options(
            selectinload(Post.tags)
        )
        .where(
            Post.author_id == author_id
        )
        .order_by(
            Post.id.desc()
        )
        .offset(offset)
        .limit(limit)
    )

    # Execute the query and return a list of Post objects.
    return list(
        db.scalars(query).all()
    )


# ==================================================
# 9. UPDATE A BLOG POST
# ==================================================

# Updates an existing blog post.
#
# post = SQLAlchemy Post object retrieved from database.
# data = validated PostUpdate schema.
#
# The user can update only the fields they provide.
def update_post(
    db: Session,
    post: Post,
    data: PostUpdate
):

    # Convert the Pydantic object into a dictionary.
    #
    # exclude_unset=True:
    # Includes only fields explicitly supplied by the user.
    #
    # exclude_none=True:
    # Ignores explicitly supplied None values.
    #
    # An empty list [] is NOT None, so it can still be
    # used to remove all tags from a post.
    update_data = data.model_dump(
        exclude_unset=True,
        exclude_none=True
    )

    try:

        # Remove title from the dictionary, if supplied.
        # We handle title separately because changing it
        # also requires generating a new slug.
        new_title = update_data.pop(
            "title",
            None
        )

        # Remove tags from the dictionary, if supplied.
        # We handle tags separately because they use
        # the many-to-many association table.
        new_tags = update_data.pop(
            "tags",
            None
        )

        # If a new title is provided and it differs
        # from the existing title, update the title and slug.
        if new_title is not None and new_title != post.title:

            post.title = new_title.strip()

            # Generate a new unique slug.
            #
            # Exclude the current post ID so that its existing
            # slug does not conflict with itself.
            post.slug = unique_slug(
                db,
                post.title,
                exclude_post_id=post.id
            )

        # If tags were supplied, update the post's tags.
        #
        # An empty list means remove all existing tags.
        if new_tags is not None:

            # Find existing tags or create missing ones.
            tags = get_or_create_tags(
                db,
                new_tags
            )

            # Replace the existing tag relationships.
            #
            # SQLAlchemy updates the post_tags association table.
            post.tags = tags

        # Update any remaining fields dynamically.
        #
        # Currently, this handles the content field.
        #
        # setattr(post, key, value) is equivalent to:
        # post.content = new_content
        for key, value in update_data.items():

            setattr(
                post,
                key,
                value
            )

        # Save all changes to PostgreSQL.
        db.commit()

        # Refresh the post object with database values.
        db.refresh(post)

    except Exception:

        # Undo pending changes if something goes wrong.
        db.rollback()

        # Pass the original error to the caller.
        raise

    # Return the updated post with its related tags.
    return get_post_by_id(db, post.id)


# ==================================================
# 10. PUBLISH A BLOG POST
# ==================================================

# Changes the status of a post to published.
#
# Publication should only be allowed after
# the route has verified that the current user
# is the post author or an authorized administrator.
def publish_post(
    db: Session,
    post: Post
):

    # Change the post status.
    post.status = "published"

    # Store the current UTC date and time.
    post.published_at = datetime.now(timezone.utc)

    # Save the changes.
    db.commit()

    # Refresh the post.
    db.refresh(post)

    # Return the updated post.
    return get_post_by_id(db, post.id)


# ==================================================
# 11. UNPUBLISH A BLOG POST
# ==================================================

# Changes a published post back into a draft.
def unpublish_post(
    db: Session,
    post: Post
):

    # Change the status back to draft.
    post.status = "draft"

    # Clear its publication date.
    post.published_at = None

    # Save the changes.
    db.commit()

    # Refresh the object.
    db.refresh(post)

    # Return the updated post.
    return get_post_by_id(db, post.id)


# ==================================================
# 12. DELETE A BLOG POST
# ==================================================

# Deletes an existing blog post.
#
# The Post model has:
# cascade="all, delete-orphan"
# on its comments relationship.
#
# SQLAlchemy will also remove the associated comments
# through that ORM relationship.
#
# The post_tags association rows are removed as part
# of deleting the post's many-to-many relationships.
# The Tag records themselves are not deleted.
def delete_post(
    db: Session,
    post: Post
):

    # Mark the post for deletion.
    db.delete(post)

    # Execute the DELETE operation in PostgreSQL.
    db.commit()

    # Return True to indicate the operation completed.
    return True


# ==================================================
# 13. CREATE A COMMENT
# ==================================================

# Creates a comment on a particular blog post.
#
# post    = SQLAlchemy Post object.
# user    = authenticated SQLAlchemy User object.
# content = comment text provided by the user.
#
# The post and user should be retrieved and authorized
# before calling this function.
def create_comment(
    db: Session,
    post: Post,
    user: User,
    content: str
):

    # Remove unnecessary spaces.
    content = content.strip()

    # Do not allow an empty comment.
    if not content:
        raise ValueError("Comment cannot be empty")

    # Create a new Comment object.
    comment = Comment(

        # Connect the comment to its blog post.
        post_id=post.id,

        # Connect the comment to the authenticated user.
        user_id=user.id,

        # Store the comment text.
        content=content,
    )

    # Add the comment to the session.
    db.add(comment)

    try:
        # Save the comment in PostgreSQL.
        db.commit()

    except Exception:

        # Undo changes if the operation fails.
        db.rollback()

        raise

    # Refresh the object to obtain database-generated values.
    db.refresh(comment)

    # Return the newly created comment.
    return comment


# ==================================================
# 14. GET A COMMENT BY ID
# ==================================================

# Retrieves an individual comment using its ID.
#
# Returns:
# Comment object if found, otherwise None.
def get_comment_by_id(
    db: Session,
    comment_id: int
):

    # db.get() retrieves an object using its primary key.
    # db.get(Comment, comment_id) works because SQLAlchemy already knows which column is the primary key from your Comment model (primary_key=True), so it automatically builds a WHERE comments.id = comment_id query for you—and even checks its memory cache first to skip a database trip if that comment was already loaded.
    return db.get(
        Comment,
        comment_id
    )


# ==================================================
# 15. GET COMMENTS FOR A PARTICULAR POST
# ==================================================

# Retrieves comments belonging to a particular blog post.
#
# offset and limit allow comment pagination.
def list_comments_for_post(
    db: Session,
    post_id: int,
    offset: int = 0,
    limit: int = 50
):

    # Select comments whose post_id matches the given ID.
    query = (
        select(Comment)

        # Load the user who wrote each comment.
        .options(
            selectinload(Comment.user)
        )

        .where(
            Comment.post_id == post_id
        )

        # Show older comments first.
        .order_by(
            Comment.created_at.asc()
        )

        .offset(offset)

        .limit(limit)
    )

    # Execute the query and return a list of comments.
    return list(
        db.scalars(query).all()
    )


# ==================================================
# 16. UPDATE A COMMENT
# ==================================================

# Updates the content of an existing comment.
#
# The API route must first verify that the current user
# is the owner of this comment or an authorized admin.
def update_comment(
    db: Session,
    comment: Comment,
    content: str
):

    # Remove unnecessary spaces.
    content = content.strip()

    # Prevent empty comments.
    if not content:
        raise ValueError("Comment cannot be empty")

    # Update the comment's content.
    comment.content = content

    # Save the updated comment.
    db.commit()

    # Refresh the comment object.
    db.refresh(comment)

    # Return the updated comment.
    return comment


# ==================================================
# 17. DELETE A COMMENT
# ==================================================

# Deletes an existing comment.
#
# The API route must check that the user
# is allowed to delete this comment.
def delete_comment(
    db: Session,
    comment: Comment
):

    # Mark the comment object for deletion.
    db.delete(comment)

    # Execute the DELETE operation.
    db.commit()

    # Return True to indicate successful completion.
    return True
