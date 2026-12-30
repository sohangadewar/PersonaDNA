from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from backend.ai.linkedin_oauth import (
    LINKEDIN_REDIRECT_URI,
    build_linkedin_authorization_url,
    validate_oauth_state,
    exchange_code_for_token,
    fetch_authorized_linkedin_data,
    create_oauth_result,
    consume_oauth_result,
)

router = APIRouter()

FRONTEND_URL = "http://localhost:5173"


def frontend_redirect(query: str):
    """Redirect to frontend and clear the OAuth state cookie."""

    response = RedirectResponse(
        url=f"{FRONTEND_URL}?{query}",
        status_code=307,
    )

    response.delete_cookie(
        key="linkedin_oauth_state",
        path="/linkedin/callback",
    )

    return response


@router.get("/linkedin/connect")
async def linkedin_connect():
    try:
        authorization_url, state = (
            build_linkedin_authorization_url()
        )

        response = RedirectResponse(
            url=authorization_url,
            status_code=307,
        )

        response.set_cookie(
            key="linkedin_oauth_state",
            value=state,
            httponly=True,
            secure=LINKEDIN_REDIRECT_URI.startswith("https://"),
            samesite="lax",
            max_age=600,
            path="/linkedin/callback",
        )

        return response

    except Exception as exc:
        print("LinkedIn connect error:", repr(exc))

        raise HTTPException(
            status_code=500,
            detail="Unable to start LinkedIn authorization.",
        ) from exc


@router.get("/linkedin/callback")
async def linkedin_callback(
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
    error_description: str = "",
):
    """Handle LinkedIn OAuth callback."""

    stored_state = request.cookies.get(
        "linkedin_oauth_state",
        "",
    )

    # Validate OAuth state first.
    if not validate_oauth_state(state, stored_state):
        print("LinkedIn OAuth state validation failed.")

        return frontend_redirect(
            "linkedin_error=invalid_state"
        )

    # Handle LinkedIn authorization errors.
    if error:
        print(
            "LinkedIn authorization error:",
            error,
            error_description,
        )

        return frontend_redirect(
            "linkedin_error=authorization_failed"
        )

    if not code:
        return frontend_redirect(
            "linkedin_error=missing_code"
        )

    try:
        # Exchange authorization code for access token.
        access_token_data = exchange_code_for_token(code)

        access_token = access_token_data.get(
            "access_token",
            "",
        )

        if not access_token:
            print(
                "LinkedIn token response did not contain access_token."
            )

            return frontend_redirect(
                "linkedin_error=token_failed"
            )

        # Fetch authorized LinkedIn profile data.
        linkedin_data = fetch_authorized_linkedin_data(
            access_token
        )

        if not linkedin_data:
            print("LinkedIn returned empty profile data.")

            return frontend_redirect(
                "linkedin_error=profile_failed"
            )

        # Store result temporarily.
        result_code = create_oauth_result(
            linkedin_data
        )

        return frontend_redirect(
            f"linkedin_result={result_code}"
        )

    except Exception as exc:
        print(
            "LinkedIn callback error:",
            repr(exc),
        )

        return frontend_redirect(
            "linkedin_error=authorization_failed"
        )


@router.get("/linkedin/result")
async def linkedin_result(code: str = ""):
    """Retrieve LinkedIn profile data using a one-time result code."""

    if not code:
        raise HTTPException(
            status_code=400,
            detail="LinkedIn result code is required.",
        )

    try:
        linkedin_data = consume_oauth_result(code)

        if not linkedin_data:
            raise HTTPException(
                status_code=404,
                detail="LinkedIn result not found or already consumed.",
            )

        return {
            "linkedin": linkedin_data
        }

    except HTTPException:
        raise

    except Exception as exc:
        print(
            "LinkedIn result error:",
            repr(exc),
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve LinkedIn result.",
        ) from exc