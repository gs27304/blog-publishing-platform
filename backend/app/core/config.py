# Import BaseSettings and SettingsConfigDict from pydantic-settings.
#
# BaseSettings automatically reads application settings
# from environment variables and .env files.
#
# SettingsConfigDict allows us to configure how settings
# should be loaded and validated.
# 
# from pydantic_settings import BaseSettings, SettingsConfigDict    if i have loaddotenv then why to use these

# load_dotenv() only reads raw text strings from your .env file into os.environ, whereas BaseSettings and SettingsConfigDict automatically convert those strings into real Python types (int, bool, str), catch missing variables the second your app starts, and give you VS Code autocomplete.


# so now i need to use load dot env or not

# No, you do not need to call load_dotenv() in your code if you are using pydantic-settings.
# When you add model_config = SettingsConfigDict(env_file=".env") inside your BaseSettings class, pydantic-settings automatically reads your .env file for you under the hood.

# show me the syntax that how my .env file is read and credentials are read

# 3. Using the Credentials in Other Files

# Anywhere you need a credential, just import settings and use dot-notation (settings.<variable_name>):
# • In database.py (to connect to PostgreSQL):
# python
# from sqlalchemy import create_engine
# from config import settings

# engine = create_engine(settings.database_url)
# Use code with caution.
# • In auth.py (to sign JWT tokens):
# python
# import jwt
# from config import settings

# token = jwt.encode(payload, settings.secret_key, algorithm="HS256")
from pydantic_settings import BaseSettings, SettingsConfigDict


# --------------------------------------------------
# 1. CREATE SETTINGS CLASS
# --------------------------------------------------

# Settings class inherits from BaseSettings.
# This means Pydantic will automatically read values
# from environment variables or the .env file.
class Settings(BaseSettings):

    # PostgreSQL database connection URL.
    # This value will be loaded from the DATABASE_URL
    # variable defined in our .env file.
    database_url: str

    # Secret key used for security-related operations,
    # such as signing and verifying JWT tokens.
    # This value will be loaded from SECRET_KEY in .env.
    secret_key: str

    # Defines how long an access token remains valid.
    # The default expiration time is 60 minutes.
    # If ACCESS_TOKEN_EXPIRE_MINUTES is not provided
    # in the .env file, Pydantic uses this default value.
    access_token_expire_minutes: int = 60

    # Defines the frontend application's URL.
    # This is useful when configuring CORS
    # to allow requests from our frontend application.
    # The default frontend URL is localhost on port 5173.
    frontend_origin: str = "http://localhost:5173"


    # --------------------------------------------------
    # 2. CONFIGURE SETTINGS
    # --------------------------------------------------

    # SettingsConfigDict defines how Pydantic
    # should load and handle application settings.
    model_config = SettingsConfigDict(

        # Tells Pydantic to read environment variables
        # from a file named .env in the project root.
        env_file=".env",

        # Ignores extra environment variables that do not
        # match any field defined in this Settings class.
        extra="ignore"
    )


# --------------------------------------------------
# 3. CREATE SETTINGS OBJECT
# --------------------------------------------------

# Create an instance of the Settings class.
#
# When this line executes, Pydantic reads the .env file,
# loads the required values, validates their data types,
# and makes them available through the settings object.
settings = Settings()