"""Entrada local: python -m api. No expone el servicio a otras interfaces."""

import uvicorn


def main():
    uvicorn.run("api.main:create_app", factory=True, host="127.0.0.1", port=8000, access_log=False)


if __name__ == "__main__":
    main()
