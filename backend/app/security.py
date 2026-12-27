
# ==================================================
# IMPORT REQUIRED LIBRARIES
# ==================================================

# datetime is used to work with date and time.
# timezone is used to create timezone-aware UTC timestamps.
# timedelta is used to calculate token expiration time.
from datetime import datetime, timedelta, timezone

# jwt comes from the PyJWT library.
# It is used to generate and verify JWT access tokens.
import jwt

# Import PasswordHash from pwdlib.
# It provides secure password hashing and verification.
from pwdlib import PasswordHash

# Depends allows FastAPI to inject dependencies
# such as the database session and authentication credentials.
from fastapi import Depends, HTTPException, status

# HTTPBearer extracts the Bearer token from the
# Authorization header of an incoming HTTP request.
#
# HTTPAuthorizationCredentials represents the extracted
# authentication scheme and token.
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

# Session represents an active SQLAlchemy database session.
from sqlalchemy.orm import Session

# Import application settings.
# settings contains secret_key and token expiration time.
from app.core.config import settings

# Import database session dependency.
# get_db provides a database session to FastAPI.
from app.database import get_db

# Import SQLAlchemy models.
# User represents the users table.
# Post represents the posts table.
from app.models import User, Post




bearer = HTTPBearer()


# ==================================================
# 1. PASSWORD HASHING SETUP
# ==================================================

# PasswordHash.recommended() creates a password hashing
# configuration using a recommended secure algorithm.
#
# With the Argon2 dependency installed, this uses Argon2id.
#
# We create this object once and reuse it throughout
# the application instead of creating it for every password.
password_hash = PasswordHash.recommended()


# ==================================================
# 2. HASH PASSWORD
# ==================================================

# This function converts an original password into
# a secure password hash before storing it in PostgreSQL.
#
# password: Original password received from the frontend.
#
# Returns:
# A hashed password string.
def hash_password(password: str) -> str:

    # password_hash.hash() generates a secure password hash.
    #
    # Example:
    # Original: mypassword123
    # Hashed: $argon2id$...
    #
    # The hash, rather than the original password,
    # will be stored in the users.password_hash column.
    return password_hash.hash(password)


# ==================================================
# 3. VERIFY PASSWORD
# ==================================================

# This function checks whether the password entered
# during login matches the stored password hash.
#
# password = Original password entered by the user.
# hashed = Previously stored password hash from PostgreSQL.
#
# Returns:
# True if the password matches.
# False if the password does not match.
def verify_password(
    password: str,
    hashed: str
) -> bool:

    # verify() compares the original password with its hash.
    #
    # Notice that we do NOT hash the password again
    # and compare the two hash strings manually.
    #
    # The password hashing library handles verification.
    return password_hash.verify(
        password,
        hashed
    )


# ==================================================
# 4. JWT CONFIGURATION
# ==================================================

# JWT signing algorithm.
#
# HS256 uses the application's secret key to sign
# and verify the JWT token.
#
# The same algorithm must be used when creating
# and verifying the token.
ALGORITHM = "HS256"

# HTTPBearer extracts the token from the Authorization header.
#
# auto_error=False means FastAPI will not automatically
# raise an error when the header is missing.
#
# We will handle missing or invalid credentials ourselves
# inside get_current_user().
# bearer = HTTPBearer(
#     auto_error=False
# )


# ==================================================
# 5. CREATE ACCESS TOKEN
# ==================================================

# This function creates a JWT access token for a user.
#
# user_id = Unique ID of the authenticated user.
#
# Returns:
# A signed JWT token string.
def create_access_token(user_id: int) -> str:

    # Calculate the token expiration date and time.
    #
    # datetime.now(timezone.utc):
    # Gets the current timezone-aware UTC time.
    #
    # timedelta(minutes=...):
    # Adds the configured expiration duration.
    #
    # The duration comes from our config.py file.
    expires = (
        datetime.now(timezone.utc)
        +
        timedelta(
            minutes=settings.access_token_expire_minutes
        )
    )

    # Create the JWT payload.
    #
    # A payload contains information about the user
    # and the token's expiration time.
    payload = {

        # "sub" means subject.
        # It identifies the user to whom the token belongs.
        #
        # We convert user_id into a string because
        # JWT subject values should be represented as strings.
        "sub": str(user_id),

        # "exp" represents the expiration timestamp.
        # After this time, the token will no longer be valid.
        "exp": expires,

        # "iat" represents the time when the token was issued.
        "iat": datetime.now(timezone.utc),
    }

    # jwt.encode() creates and signs the JWT token.
    token = jwt.encode(

        # Information stored inside the token.
        payload,

        # Secret key used to sign the token.
        # This comes from the .env file through config.py.
        settings.secret_key,

        # Signing algorithm.
        algorithm=ALGORITHM,
    )

    # Return the generated access token.
    return token


# ==================================================
# 6. GET CURRENT AUTHENTICATED USER
# ==================================================

# This function identifies which user is making
# the current API request.
#
# It is used as a FastAPI dependency in protected routes.
#
# credentials = Extracted JWT Bearer credentials.
# db = Database session provided by get_db().
#
# Returns:
# The authenticated SQLAlchemy User object.
def get_current_user(

    # Depends(bearer) tells FastAPI to execute the
    # HTTPBearer dependency and extract the token.
    credentials: HTTPAuthorizationCredentials = Depends(bearer),

    # Depends(get_db) tells FastAPI to execute get_db()
    # and provide a database session.
    db: Session = Depends(get_db),
) -> User:

    # ----------------------------------------------
    # STEP 1: CHECK WHETHER TOKEN EXISTS
    # ----------------------------------------------

    # If the Authorization header is missing
    # or does not contain valid Bearer credentials,
    # reject the request.
    if credentials is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Check that the authentication scheme is Bearer.
    if credentials.scheme.lower() != "bearer":

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Extract the actual JWT token string.
    #
    # Example:
    # Authorization: Bearer eyJhbGciOi...
    #
    # credentials.credentials contains:
    # eyJhbGciOi...
    token = credentials.credentials

    # ----------------------------------------------
    # STEP 2: VERIFY AND DECODE JWT TOKEN
    # ----------------------------------------------

    try:

        # jwt.decode() verifies the token's signature
        # and checks whether the token has expired.
        #
        # It also returns the payload stored inside the token.
        payload = jwt.decode(

            # Token received from the frontend.
            token,

            # Secret key used to verify the signature.
            settings.secret_key,

            # Only allow the expected signing algorithm.
            algorithms=[ALGORITHM],

            # Require the subject and expiration claims.
            options={
                "require": ["sub", "exp"]
            },
        )

        # ------------------------------------------
        # STEP 3: EXTRACT USER ID
        # ------------------------------------------

        # Extract the user ID from the "sub" field.
        #
        # JWT stores the subject as a string,
        # so int() converts it into an integer.
        #
        # Example:
        # "sub": "5"
        # user_id = 5
        user_id = int(payload["sub"])

        # User IDs should be positive integers.
        if user_id <= 0:
            raise ValueError("Invalid user ID")

    except (jwt.InvalidTokenError, TypeError, ValueError, KeyError):

        # This block executes if:
        # 1. Token signature is invalid.
        # 2. Token has expired.
        # 3. Token payload is malformed.
        # 4. User ID is missing or invalid.
        #
        # Reject the request with HTTP 401.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # ----------------------------------------------
    # STEP 4: FIND USER IN DATABASE
    # ----------------------------------------------

    # db.get() retrieves a User object using its primary key.
    #
    # Example:
    # If user_id = 5, SQLAlchemy searches for user ID 5.
    #
    # If the user does not exist, it returns None.
    user = db.get(
        User,
        user_id
    )

    # If the user no longer exists in PostgreSQL,
    # reject the request.
    if user is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Return the authenticated User object.
    #
    # FastAPI will provide this object to the protected
    # API endpoint that depends on get_current_user().
    return user


# ==================================================
# 7. POST OWNERSHIP CHECK
# ==================================================

# This function handles authorization for blog posts.
#
# post = SQLAlchemy Post object being accessed.
# user = Currently authenticated User object.
#
# Rules:
# 1. The post author can manage their own post.
# 2. An administrator can manage any post.
# 3. Other users are not allowed to manage the post.
#
# Returns:
# None if access is allowed.
# Raises HTTP 403 if access is denied.
def check_post_ownership(
    post: Post,
    user: User
) -> None:

    # Compare the post author's ID with the current user's ID.
    #
    # If the IDs are different AND the user is not an admin,
    # deny access.
    #
    # != means NOT EQUAL TO.
    # and means both conditions must be True.
    if (
        post.author_id != user.id
        and user.role != "admin"
    ):

        # HTTP 403 means the user is authenticated
        # but does not have permission to perform this action.
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can manage only your own posts",
        )

    # If neither condition caused an exception,
    # the user is allowed to continue.
