from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend import (
    create_trip_plan,
    delete_saved_trip,
    get_saved_trip,
    list_saved_trips,
    save_trip,
)

app = FastAPI(
    title="TripMind",
    description="AI-powered trip planning assistant",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"request": request})


@app.get("/health")
async def healthcheck():
    return {"status": "ok", "service": "tripmind"}


@app.post("/api/plan")
async def plan_trip(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Request body must be valid JSON."})

    try:
        plan = create_trip_plan(payload)
        saved_plan = save_trip({**plan, "id": None})
        return {**plan, "id": saved_plan["id"], "created_at": saved_plan["created_at"]}
    except ValueError as exc:
        return JSONResponse(status_code=400, content={"detail": str(exc)})
    except Exception as exc:  # pragma: no cover - safety fallback
        return JSONResponse(status_code=500, content={"detail": f"Unable to generate trip plan: {exc}"})


@app.get("/api/trips")
async def get_trips():
    return list_saved_trips()


@app.get("/api/trips/{trip_id}")
async def get_trip(trip_id: str):
    plan = get_saved_trip(trip_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Trip not found")
    return plan


@app.delete("/api/trips/{trip_id}")
async def delete_trip(trip_id: str):
    deleted = delete_saved_trip(trip_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Trip not found")
    return {"status": "deleted", "id": trip_id}


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
