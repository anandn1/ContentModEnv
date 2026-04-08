"""
Entry point for openenv serve / uv run server.
Delegates to the real app package.
"""
import uvicorn

from content_mod_env.server.app import app  # noqa: F401


def main() -> None:
    uvicorn.run("content_mod_env.server.app:app", host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
