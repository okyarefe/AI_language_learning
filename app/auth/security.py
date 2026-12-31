from fastapi.security import HTTPBearer

# Only documents the header for now. Issue #4 adds the real token verification.
firebase_token = HTTPBearer(scheme_name="Firebase ID token", bearerFormat="JWT", auto_error=False)
