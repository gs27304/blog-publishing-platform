
# ==================================================
# IMPORT REQUIRED LIBRARIES
# ==================================================

# APIRouter allows us to create separate groups
# of API endpoints.
#
# Depends allows FastAPI to inject dependencies.
#
# HTTPException is used to return API errors.
#
# status provides standard HTTP status codes.
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

# Session represents an active SQLAlchemy database session.
from sqlalchemy.orm import Session

# Import database dependency.
# get_db provides a database session to our API routes.
from app.database import get_db

# Import Pydantic schemas.
#
# UserCreate validates registration information.
# UserLogin validates login information.
# UserOut defines the safe registration response.
# Token defines the JWT login response.
from app.schemas import (
    UserCreate,
    UserLogin,
    UserOut,
    Token,
)

# Import CRUD operations.
# These functions handle database-related logic.
from app import crud

# Import JWT token generation function.
#
# This function generates a signed access token
# after successful login.
from app.security import create_access_token


# ==================================================
# 1. CREATE AUTHENTICATION ROUTER
# ==================================================

# APIRouter groups related endpoints together.
#
# prefix="/auth":
# Every endpoint in this router starts with /auth.
#
# tags=["Authentication"]:
# Groups these endpoints under Authentication
# in the automatic FastAPI Swagger documentation.
router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


# ==================================================
# 2. USER REGISTRATION ENDPOINT
# ==================================================

# @router.post() tells FastAPI that this endpoint
# accepts HTTP POST requests.
#
# Final URL:
# POST /auth/register
#
# response_model=UserOut:
# Defines the structure of the response.
#
# status_code=201:
# HTTP 201 means a resource was successfully created.
@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
)

# Define the registration function.
def register(

    # data contains the information submitted
    # by the user in the registration request.
    #
    # UserCreate automatically validates:
    # name, email, and password.
    data: UserCreate,

    # Depends(get_db) tells FastAPI to execute get_db()
    # and provide a database session.
    db: Session = Depends(get_db),
):

    try:

        # Call the CRUD function to register the user.
        #
        # register_user() handles:
        # 1. Duplicate email checking.
        # 2. Password hashing.
        # 3. Creating the User object.
        # 4. Saving the user in PostgreSQL.
        #
        # It returns the newly created User object.
        user = crud.register_user(
            db,
            data
        )

    except ValueError as exc:

        # The CRUD function raises ValueError
        # when an email is already registered.
        #
        # HTTP 409 means a conflict with existing data.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    # Return the newly created User object.
    #
    # FastAPI uses UserOut to convert the SQLAlchemy
    # object into a safe JSON response.
    #
    # Password and password_hash will not be exposed.
    return user


# ==================================================
# 3. USER LOGIN ENDPOINT
# ==================================================

# @router.post() creates another HTTP POST endpoint.
#
# Final URL:
# POST /auth/login
#
# response_model=Token:
# Ensures the response contains access_token
# and token_type.
@router.post(
    "/login",
    response_model=Token,
)

# Define the login function.
def login(

    # data contains the email and password
    # submitted by the user.
    #
    # UserLogin validates the email format
    # and ensures the password is a string.
    data: UserLogin,

    # Provides a database session.
    db: Session = Depends(get_db),
):

    # STEP 1:
    # Authenticate the user.
    #
    # authenticate_user() checks whether:
    # 1. The email exists in PostgreSQL.
    # 2. The password matches the stored hash.
    user = crud.authenticate_user(
        db,
        str(data.email),
        data.password
    )

    # STEP 2:
    # Check whether authentication failed.
    #
    # If user is None, either:
    # The email does not exist,
    # or the password is incorrect.
    if user is None:

        # HTTP 401 means the user is not authenticated.
        #
        # We return a generic message instead of telling
        # the user whether the email or password was wrong.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",

            # Tells the client that Bearer authentication
            # is required.
            headers={
                "WWW-Authenticate": "Bearer"
            },
        )

    # STEP 3:
    # Generate a JWT access token.
    #
    # user.id identifies the authenticated user.
    #
    # create_access_token() also adds an expiration time
    # and signs the token using the secret key.
    access_token = create_access_token(
        user.id
    )

    # STEP 4:
    # Return the access token to the frontend.
    #
    # The frontend will use this token when accessing
    # protected endpoints.
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }
