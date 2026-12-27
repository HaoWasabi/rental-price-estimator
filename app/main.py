from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app.api.v1.rental_price import router
from app.api.v1.land_price import router as land_price_router


BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="Rental Price Estimation API",
    version="1.0.0",
    description="Estimate rental prices based on land data"
)

app.include_router(router)
app.include_router(land_price_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.get("/playground")
async def playground():
    return FileResponse(BASE_DIR / "index.html")