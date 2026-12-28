
# ==================================================
# IMPORT REQUIRED LIBRARIES
# ==================================================

# FastAPI is used to create our main application.
from fastapi import FastAPI

# CORSMiddleware allows our frontend application
# to communicate with our backend API even when
# they run on different origins (ports or domains).
from fastapi.middleware.cors import CORSMiddleware

# Import settings from config.py.
#
# settings contains our frontend_origin,
# which specifies the URL of our frontend application.
from app.core.config import settings

# Import all API routers.
#
# auth contains registration and login endpoints.
# posts contains blog post and comment endpoints.
from app.routers import auth, posts


# ==================================================
# 1. CREATE FASTAPI APPLICATION
# ==================================================

# FastAPI() creates the main application instance.
#
# title:
# Name displayed in Swagger API documentation.
#
# version:
# Version number of our API.
app = FastAPI(
    title="Blog and Publishing Platform",
    version="1.0.0"
)


# ==================================================
# 2. CONFIGURE CORS MIDDLEWARE
# ==================================================

# CORS stands for Cross-Origin Resource Sharing.
#
# It controls which frontend origins are allowed
# to communicate with our backend API.
#
# For example:
# Backend: http://localhost:8000
# Frontend: http://localhost:5173
#
# Since these URLs have different ports,
# they are considered different origins.
#
# CORSMiddleware allows communication between them.


# means whatever request frontend sends allow the origin, credentials, methods, and headers to be accepted by the backend. This is important for enabling the frontend to interact with the backend API without running into cross-origin issues. 
app.add_middleware(
    CORSMiddleware,

    # Only allow requests from the frontend URL
    # defined in our .env file through config.py.
    #
    # Example:
    # http://localhost:5173
    allow_origins=[settings.frontend_origin],

    # Allows cookies and authentication credentials
    # to be included in cross-origin requests.
    allow_credentials=True,

    # Allows all HTTP methods:
    # GET, POST, PUT, PATCH, DELETE, OPTIONS, etc.
    allow_methods=["*"],

    # Allows all request headers.
    #
    # This is useful because our frontend sends
    # the Authorization header containing JWT tokens.
    allow_headers=["*"],
)


# ==================================================
# 3. REGISTER AUTHENTICATION ROUTER
# ==================================================

# include_router() connects another router
# to our main FastAPI application.
#
# auth.router contains:
#
# POST /auth/register
# POST /auth/login
#
# These endpoints become part of the main application. Means now my application can handle requests to /auth/register and /auth/login.
app.include_router(auth.router)


# ==================================================
# 4. REGISTER POSTS AND COMMENTS ROUTER
# ==================================================

# Include the posts router in the main application.
#
# posts.router contains:
#
# GET    /posts
# POST   /posts
# GET    /posts/{slug}
# PATCH  /posts/{post_id}
# DELETE /posts/{post_id}
#
# It also contains:
# Publish and unpublish endpoints,
# comment endpoints,
# and author's published posts endpoint.
# These endpoints become part of the main application. Means now my application can handle requests to /posts, /posts/{slug}, /posts/{post_id}, etc.
app.include_router(posts.router)


# ==================================================
# 5. CREATE HOME / ROOT ENDPOINT
# ==================================================

# @app.get("/") creates an HTTP GET endpoint.
#
# The "/" represents the root URL of our application.
#
# Example:
# http://127.0.0.1:8000/
#
# This endpoint can be used to check whether
# our backend application is running.
@app.get(
    "/",
    tags=["Home"]
)

# Define the home endpoint function.
def home():

    # Return a JSON response confirming
    # that our Blog API is running.
    return {
        "message": "Blog and Publishing Platform API is running"
    }
