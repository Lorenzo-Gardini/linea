"""The browser opens only once the port is bound (phase 3 open point)."""

import pytest


def test_browser_opens_after_startup_and_not_when_bind_fails(tmp_path):
    import uvicorn

    from planner.cli import _Server

    async def app(scope, receive, send):  # minimal ASGI app
        if scope["type"] == "lifespan":
            while (await receive())["type"] != "lifespan.shutdown":
                await send({"type": "lifespan.startup.complete"})
            await send({"type": "lifespan.shutdown.complete"})

    opened: list[int] = []

    def ready():
        opened.append(1)
        server.should_exit = True

    server = _Server(
        uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error"), on_ready=ready
    )
    server.run()
    assert opened == [1]

    # 192.0.2.1 (TEST-NET-1) is never a local address: binding fails
    config = uvicorn.Config(app, host="192.0.2.1", port=8999, log_level="critical")
    with pytest.raises(SystemExit):
        _Server(config, on_ready=ready).run()
    assert opened == [1]
