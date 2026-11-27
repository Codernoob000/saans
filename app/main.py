from fastapi import FastAPI


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(title="Saans")

    @application.get("/healthz")
    def healthz() -> dict[str, str]:
        """Return liveness status."""
        return {"status": "ok"}

    return application


app = create_app()
