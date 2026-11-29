"""Run the complete app on loopback, with SQLite and the built frontend."""

import os

import uvicorn

from scripts.manage import env_file


if __name__ == "__main__":
    os.environ.update(env_file())
    os.environ["SERVICE_ROLE"] = "all"
    os.environ["SERVICE_MODE"] = "local"
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000)
