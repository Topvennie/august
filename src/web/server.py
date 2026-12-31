import logging

from aiohttp import web

from config import get_settings
from web.oauth import callback, confirm, start

logger = logging.getLogger(__name__)


class WebServerError(Exception):
    def __init__(self, port: int, reason: str) -> None:
        super().__init__(f"port {port}: {reason}")
        self.port = port
        self.reason = reason


async def start_web_server() -> web.AppRunner:
    port = get_settings().web_port
    app = web.Application()
    app.add_routes(
        [
            web.get("/oauth2/start", start),
            web.get("/oauth2/callback", callback),
            web.post("/oauth2/confirm", confirm),
        ]
    )

    # Request lines contain OAuth codes and states, so the access log stays off
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    try:
        await web.TCPSite(runner, "0.0.0.0", port).start()
    except OSError as error:
        await runner.cleanup()
        raise WebServerError(port, str(error)) from error

    logger.info(f"Web server listening on port {port}")
    return runner
