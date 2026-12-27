
# ==================================================
# IMPORT REQUIRED LIBRARIES
# ==================================================

# APIRouter groups related API endpoints together.
#
# Depends injects dependencies such as the database
# session and currently authenticated user.
#
# HTTPException returns HTTP error responses.
#
# Query adds validation rules to query parameters.
#
# status provides standard HTTP status codes.
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)

# Session represents an active SQLAlchemy database session.
from sqlalchemy.orm import Session, selectinload

# select is used to create SQL SELECT queries.
from sqlalchemy import select

# Import database dependency.
# get_db provides a database session to API endpoints.
from app.database import get_db

# Import SQLAlchemy models.
#
# Post represents the posts table.
# User represents the users table.
# Comment represents the comments table.
from app.models import Post, User, Comment

# Import Pydantic schemas.
#
# PostCreate validates incoming post creation data.
# PostUpdate validates incoming post update data.
# PostOut defines the post response structure.
# CommentCreate validates new comment data.
# CommentUpdate validates comment update data.
# CommentOut defines the comment response structure.
from app.schemas import (
    PostCreate,
    PostUpdate,
    PostOut,
    CommentCreate,
    CommentUpdate,
    CommentOut,
    AuthorOut,
)

# Import CRUD operations.
# These functions perform the actual database operations.
from app import crud

# Import authentication and authorization functions.
#
# get_current_user identifies the logged-in user.
#
# check_post_ownership checks whether the current user
# is the post author or an administrator.
from app.security import (
    get_current_user,
    check_post_ownership,
)


# ==================================================
# 1. CREATE POSTS ROUTER
# ==================================================

# APIRouter creates a separate group of API endpoints.
#
# tags:
# Groups these endpoints under "Posts and Comments"
# in the FastAPI Swagger documentation.
#
# We are not adding a prefix here because our endpoint
# URLs already contain /posts and /comments.
router = APIRouter(
    tags=["Posts and Comments"]
)


@router.get(
    "/me/posts",
    response_model=list[PostOut],
)
def my_posts(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return crud.list_author_posts(
        db,
        user.id,
        offset=offset,
        limit=limit,
    )


# ==================================================
# 2. HELPER FUNCTION: GET AN OWNED POST
# ==================================================

# This is a helper function, not an API endpoint.
#
# It retrieves a post and checks whether the current
# user is allowed to manage it.
#
# db = Database session.
# post_id = ID of the requested post.
# user = Currently authenticated User object.
#
# Returns:
# The Post object if it exists and the user has permission.
def owned_post(
    db: Session,
    post_id: int,
    user: User,
) -> Post:

    # STEP 1:
    # Retrieve the post from PostgreSQL using its ID.
    post = crud.get_post_by_id(
        db,
        post_id
    )

    # STEP 2:
    # If the post does not exist, return HTTP 404.
    if post is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    # STEP 3:
    # Check whether the logged-in user owns the post
    # or has the administrator role.
    #
    # If access is denied, this function raises HTTP 403.
    check_post_ownership(
        post,
        user
    )

    # STEP 4:
    # Return the post if access is allowed.
    return post


# ==================================================
# 3. HELPER FUNCTION: GET AN OWNED COMMENT
# ==================================================

# This is another helper function, not an API endpoint.
#
# It checks whether a comment belongs to the current user
# or whether the current user is an administrator.
def owned_comment(
    db: Session,
    comment_id: int,
    user: User,
) -> Comment:

    # Retrieve the comment using its primary key.
    comment = crud.get_comment_by_id(
        db,
        comment_id
    )

    # Return HTTP 404 if the comment does not exist.
    if comment is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comment not found",
        )

    # Check whether the current user is the comment owner.
    #
    # Administrators are also allowed to manage comments.
    if (
        comment.user_id != user.id
        and user.role != "admin"
    ):

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can manage only your own comments",
        )

    # Return the comment if permission is granted.
    return comment


# ==================================================
# 4. ENDPOINT: BROWSE PUBLISHED POSTS
# ==================================================

# HTTP GET means the client wants to retrieve information.
#
# Final URL:
# GET /posts
#
# response_model=list[PostOut]:
# The response will be a list of blog post objects.
@router.get(
    "/posts",
    response_model=list[PostOut],
)

# Define the browse posts endpoint.
def browse_posts(

    # offset determines how many posts should be skipped.
    #
    # Query(0, ge=0):
    # Default value is 0.
    # ge=0 means greater than or equal to zero.
    #
    # This is a URL query parameter.
    # Example: /posts?offset=10
    offset: int = Query(
        default=0,
        ge=0,
    ),

    # limit determines the maximum number of posts returned.
    #
    # Default value is 10.
    # ge=1 means at least 1 post.
    # le=100 means at most 100 posts per request.
    #
    # Example: /posts?offset=0&limit=10
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),

    # FastAPI executes get_db() and provides
    # a database session to this endpoint.
    db: Session = Depends(get_db),
):

    # Call the CRUD function to retrieve published posts.
    #
    # list_published_posts() handles:
    # 1. Filtering by published status.
    # 2. Ordering by publication date.
    # 3. Skipping records using offset.
    # 4. Limiting results using limit.
    posts = crud.list_published_posts(
        db,
        offset,
        limit
    )

    # Return the list of posts.
    return posts


# ==================================================
# 5. ENDPOINT: CREATE A BLOG POST
# ==================================================

# HTTP POST means the client wants to create
# a new resource in the application.
#
# Final URL:
# POST /posts
#
# Authentication is required for this endpoint.
@router.post(
    "/posts",
    response_model=PostOut,
    status_code=status.HTTP_201_CREATED,
)

# Define the create post endpoint.
def create_post(

    # Incoming JSON data is validated using PostCreate.
    #
    # Expected fields:
    # title, content, tags.
    data: PostCreate,

    # Provides a database session.
    db: Session = Depends(get_db),

    # Retrieves the currently authenticated user.
    #
    # FastAPI executes get_current_user(), which:
    # 1. Extracts the JWT token.
    # 2. Verifies the token.
    # 3. Finds the user in PostgreSQL.
    #
    # The returned User object is assigned to user.
    user: User = Depends(get_current_user),
):

    # Call the CRUD function.
    #
    # The user object is passed separately.
    # The backend determines the author_id using user.id.
    #
    # The frontend cannot choose the author ID.
    post = crud.create_post(
        db,
        data,
        user
    )

    # Return the newly created post.
    return post


# ==================================================
# 6. ENDPOINT: GET AN INDIVIDUAL PUBLISHED POST
# ==================================================

# HTTP GET retrieves one particular blog post.
#
# Final URL:
# GET /posts/{slug}
#
# Example:
# GET /posts/learn-python
#
# Only published posts are publicly accessible.
@router.get(
    "/posts/{slug}",
    response_model=PostOut,
)

# Define the individual post endpoint.
def read_post(

    # slug is a path parameter.
    #
    # Example:
    # For /posts/learn-python,
    # slug = "learn-python".
    slug: str,

    # Provides a database session.
    db: Session = Depends(get_db),
):

    # Build a SELECT query for the Post table.
    #
    # select(Post) tells SQLAlchemy to retrieve Post objects.
    #
    # selectinload(Post.tags):
    # Loads the tags associated with the post.
    #
    # selectinload(Post.author):
    # Loads information about the post author.
    #
    # where():
    # Filters by slug and published status.
    #
    # This query returns only published posts.
    post = db.scalar(
        select(Post)
        .options(
            selectinload(Post.tags),
            selectinload(Post.author),
        )
        .where(
            Post.slug == slug,
            Post.status == "published",
        )
    )

    # If the post does not exist or is not published,
    # return HTTP 404.
    if post is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    # Return the published post.
    return post


# ==================================================
# 7. ENDPOINT: UPDATE A BLOG POST
# ==================================================

# HTTP PATCH is used for partial updates.
#
# Final URL:
# PATCH /posts/{post_id}
#
# Authentication and ownership verification are required.
@router.patch(
    "/posts/{post_id}",
    response_model=PostOut,
)

# Define the update post endpoint.
def edit_post(

    # ID of the post that needs to be updated.
    # This comes from the URL.
    post_id: int,

    # Incoming update information.
    #
    # Only fields provided by the user are updated.
    data: PostUpdate,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
):

    # STEP 1:
    # Retrieve the post and verify ownership.
    #
    # If the post does not exist, HTTP 404 is raised.
    # If the user is not the author or admin, HTTP 403
    # is raised.
    post = owned_post(
        db,
        post_id,
        user
    )

    # STEP 2:
    # Update the post using the CRUD function.
    #
    # update_post() handles:
    # 1. Updating supplied fields.
    # 2. Regenerating the slug when the title changes.
    # 3. Updating tags when supplied.
    # 4. Saving changes in PostgreSQL.
    updated_post = crud.update_post(
        db,
        post,
        data
    )

    # Return the updated post.
    return updated_post


# ==================================================
# 8. ENDPOINT: DELETE A BLOG POST
# ==================================================

# HTTP DELETE removes a resource.
#
# Final URL:
# DELETE /posts/{post_id}
#
# Only the post owner or an administrator can delete it.
@router.delete(
    "/posts/{post_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

# Define the delete post endpoint.
def remove_post(

    # ID of the post to delete.
    post_id: int,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
) -> None:

    # Retrieve the post and check ownership.
    post = owned_post(
        db,
        post_id,
        user
    )

    # Delete the post using the CRUD function.
    crud.delete_post(
        db,
        post
    )

    # Return nothing.
    #
    # HTTP 204 means the operation succeeded
    # and there is no response body.
    return None


# ==================================================
# 9. ENDPOINT: PUBLISH A BLOG POST
# ==================================================

# HTTP PATCH changes the status of an existing post.
#
# Final URL:
# PATCH /posts/{post_id}/publish
#
# Only the post owner or an administrator can publish it.
@router.patch(
    "/posts/{post_id}/publish",
    response_model=PostOut,
)

# Define the publish endpoint.
def publish(

    # ID of the post that should be published.
    post_id: int,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
):

    # First, retrieve the post and check permissions.
    post = owned_post(
        db,
        post_id,
        user
    )

    # Call the publish CRUD function.
    #
    # It changes:
    # status = "published"
    # published_at = current UTC date and time
    #
    # This matches our earlier crud.py implementation.
    updated_post = crud.publish_post(
        db,
        post
    )

    # Return the published post.
    return updated_post


# ==================================================
# 10. ENDPOINT: UNPUBLISH A BLOG POST
# ==================================================

# HTTP PATCH changes the post status back to draft.
#
# Final URL:
# PATCH /posts/{post_id}/unpublish
#
# Only the post owner or an administrator can unpublish it.
@router.patch(
    "/posts/{post_id}/unpublish",
    response_model=PostOut,
)

# Define the unpublish endpoint.
def unpublish(

    # ID of the post that should be unpublished.
    post_id: int,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
):

    # Retrieve the post and check ownership.
    post = owned_post(
        db,
        post_id,
        user
    )

    # Call the unpublish CRUD function.
    #
    # It changes:
    # status = "draft"
    # published_at = None
    updated_post = crud.unpublish_post(
        db,
        post
    )

    # Return the unpublished post.
    return updated_post


# ==================================================
# 11. ENDPOINT: ADD A COMMENT
# ==================================================

# HTTP POST creates a new comment.
#
# Final URL:
# POST /posts/{post_id}/comments
#
# Authentication is required.
#
# Users can comment only on published posts.
@router.post(
    "/posts/{post_id}/comments",
    response_model=CommentOut,
    status_code=status.HTTP_201_CREATED,
)

# Define the add comment endpoint.
def create_comment(

    # ID of the post on which the comment is being added.
    post_id: int,

    # Comment data validated by CommentCreate.
    #
    # Expected field:
    # content
    data: CommentCreate,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
):

    # STEP 1:
    # Find the post in PostgreSQL.
    post = crud.get_post_by_id(
        db,
        post_id
    )

    # STEP 2:
    # Check whether the post exists and is published.
    #
    # We return 404 when the post is missing or is a draft.
    if post is None or post.status != "published":

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Published post not found",
        )

    try:

        # STEP 3:
        # Create the comment.
        #
        # We pass the actual Post and User objects.
        #
        # The CRUD function uses:
        # post.id to determine post_id.
        # user.id to determine user_id.
        #
        # This prevents a user from submitting
        # someone else's user_id.
        comment = crud.create_comment(
            db,
            post,
            user,
            data.content
        )

    except ValueError as exc:

        # Return HTTP 422 for invalid comment content.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # Return the newly created comment.
    return comment


# ==================================================
# 12. ENDPOINT: GET COMMENTS FOR A POST
# ==================================================

# HTTP GET retrieves comments belonging to a blog post.
#
# Final URL:
# GET /posts/{post_id}/comments
#
# Only comments on publicly published posts
# can be viewed through this endpoint.
@router.get(
    "/posts/{post_id}/comments",
    response_model=list[CommentOut],
)

# Define the list comments endpoint.
def get_post_comments(

    # ID of the blog post.
    post_id: int,

    # Skip a specified number of comments.
    offset: int = Query(
        default=0,
        ge=0,
    ),

    # Maximum comments returned in one request.
    limit: int = Query(
        default=50,
        ge=1,
        le=100,
    ),

    # Database session.
    db: Session = Depends(get_db),
):

    # Check whether the post exists and is published.
    post = crud.get_post_by_id(
        db,
        post_id
    )

    if post is None or post.status != "published":

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Published post not found",
        )

    # Retrieve comments belonging to this post.
    #
    # list_comments_for_post() handles:
    # 1. Filtering by post_id.
    # 2. Loading related users.
    # 3. Ordering comments by creation time.
    # 4. Pagination.
    comments = crud.list_comments_for_post(
        db,
        post_id,
        offset,
        limit
    )

    # Return the comments.
    return comments


# ==================================================
# 13. ENDPOINT: GET POSTS BY AUTHOR
# ==================================================

# Public author profile details, excluding account credentials.
@router.get(
    "/users/{user_id}",
    response_model=AuthorOut,
)
def author_profile(
    user_id: int,
    db: Session = Depends(get_db),
):
    author = db.get(User, user_id)
    if author is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Author not found",
        )
    return author


# HTTP GET retrieves published posts written
# by a particular author.
#
# Final URL:
# GET /users/{user_id}/posts
#
# This endpoint is public.
# It returns published posts only, never drafts.
@router.get(
    "/users/{user_id}/posts",
    response_model=list[PostOut],
)

# Define the author's posts endpoint.
def posts_by_author(

    # ID of the author whose posts we want.
    # This is a path parameter.
    user_id: int,

    # Pagination parameters.
    offset: int = Query(
        default=0,
        ge=0,
    ),

    limit: int = Query(
        default=10,
        ge=1,
        le=100,
    ),

    # Database session.
    db: Session = Depends(get_db),
):

    # First, check whether the author exists.
    author = db.get(
        User,
        user_id
    )

    if author is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Author not found",
        )

    # Build a SELECT query for the Post table.
    #
    # Only retrieve posts:
    # 1. Belonging to this author.
    # 2. Having status "published".
    #
    # Load tags and author relationships efficiently.
    query = (
        select(Post)
        .options(
            selectinload(Post.tags),
            selectinload(Post.author),
        )
        .where(
            Post.author_id == user_id,
            Post.status == "published",
        )
        .order_by(
            Post.published_at.desc().nullslast(),
            Post.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )

    # Execute the query and retrieve Post objects.
    posts = db.scalars(query).all()

    # Return the author's published posts.
    return list(posts)


# ==================================================
# 14. ENDPOINT: UPDATE A COMMENT
# ==================================================

# HTTP PATCH partially updates a comment.
#
# Final URL:
# PATCH /comments/{comment_id}
#
# Only the comment author or an administrator
# is allowed to update the comment.
@router.patch(
    "/comments/{comment_id}",
    response_model=CommentOut,
)

# Define the update comment endpoint.
def edit_comment(

    # ID of the comment to update.
    comment_id: int,

    # Incoming comment update information.
    #
    # CommentUpdate contains the content field.
    data: CommentUpdate,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
):

    # STEP 1:
    # Find the comment and verify permissions.
    comment = owned_comment(
        db,
        comment_id,
        user
    )

    try:

        # STEP 2:
        # Update the comment content.
        #
        # crud.update_comment() changes the content
        # and saves the changes in PostgreSQL.
        updated_comment = crud.update_comment(
            db,
            comment,
            data.content
        )

    except ValueError as exc:

        # Return a validation error if content is empty.
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # STEP 3:
    # Return the updated comment.
    return updated_comment


# ==================================================
# 15. ENDPOINT: DELETE A COMMENT
# ==================================================

# HTTP DELETE removes a comment from the database.
#
# Final URL:
# DELETE /comments/{comment_id}
#
# Only the comment author or an administrator
# can delete the comment.
@router.delete(
    "/comments/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)

# Define the delete comment endpoint.
def remove_comment(

    # ID of the comment to delete.
    comment_id: int,

    # Database session.
    db: Session = Depends(get_db),

    # Currently authenticated user.
    user: User = Depends(get_current_user),
) -> None:

    # Find the comment and check ownership.
    comment = owned_comment(
        db,
        comment_id,
        user
    )

    # Delete the comment using the CRUD function.
    crud.delete_comment(
        db,
        comment
    )

    # Return no response body because HTTP 204
    # indicates successful deletion without content.
    return None
