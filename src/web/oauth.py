import html
import logging

from aiohttp import web

from health import LinkError, complete_link, confirm_switch, link_redirect_url
from web.html import page

logger = logging.getLogger(__name__)


async def start(request: web.Request) -> web.Response:
    state = request.query.get("state")
    if state is None:
        return _invalid_link_page()

    try:
        url = link_redirect_url(state)
    except LinkError as error:
        return page("Linking failed", error.message, status=400)

    raise web.HTTPFound(url)


async def callback(request: web.Request) -> web.Response:
    query = request.query
    if "error" in query:
        return page(
            "Linking cancelled",
            "You didn't give August access. Run /link in Discord to try again.",
        )

    state = query.get("state")
    code = query.get("code")
    if state is None or code is None:
        return _invalid_link_page()

    try:
        switch_token = await complete_link(state, code)
    except LinkError as error:
        return page("Linking failed", error.message, status=400)
    except Exception as error:
        logger.error("OAuth callback failed", exc_info=error)
        return _failure_page()

    if switch_token is not None:
        token = html.escape(switch_token)
        return page(
            "Switch Google account?",
            "Your Discord account is linked to a different Google account. "
            "Switching deletes all your stored stats and loads the last 30 days "
            "from the new account.",
            extra_html=(
                '<form method="post" action="/oauth2/confirm">'
                f'<input type="hidden" name="token" value="{token}">'
                '<button type="submit">Switch account</button>'
                "</form>"
            ),
        )

    return page(
        "Google Health linked", "You can close this tab and go back to Discord."
    )


async def confirm(request: web.Request) -> web.Response:
    form = await request.post()
    token = form.get("token")
    if not isinstance(token, str):
        return _invalid_link_page()

    try:
        await confirm_switch(token)
    except LinkError as error:
        return page("Linking failed", error.message, status=400)
    except Exception as error:
        logger.error("OAuth switch confirmation failed", exc_info=error)
        return _failure_page()

    return page(
        "Google account switched", "You can close this tab and go back to Discord."
    )


def _invalid_link_page() -> web.Response:
    return page(
        "Invalid link",
        "This link is not valid. Run /link in Discord to get a new one.",
        status=400,
    )


def _failure_page() -> web.Response:
    return page(
        "Something went wrong",
        "Linking couldn't be completed. Please try again later.",
        status=500,
    )
