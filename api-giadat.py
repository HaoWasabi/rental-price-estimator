import os
import traceback
import httpx
from fastapi import FastAPI, HTTPException, Query

app = FastAPI()

PARTNER_API_BASE = os.getenv("LAND_PRICE_API_BASE", "https://api.dulieuphapluat.vn/v1").strip()
PARTNER_API_KEY = os.getenv("LAND_PRICE_API_KEY", "dlpl_live_Mq4oGNryG0JG6YKi5JE4EcD95qscoPCcTraUV0").strip()
@app.get("/api/v1/land-prices")
async def get_land_prices(
    province_code: str = Query(...),
    ward_code: str | None = None,
    street_name: str | None = None,
    land_type: str | None = None,
    year: int = 2026,
):
    if not PARTNER_API_BASE or not PARTNER_API_KEY:
        raise HTTPException(status_code=500, detail="MISSING_ENV")

    # Map sang tên tham số phía DLPL API
    params = {
        "province_id": province_code,
        "year": year,
    }
    if ward_code:
        params["ward_id"] = ward_code
    if street_name:
        params["street_name"] = street_name
    if land_type:
        params["land_type_id"] = land_type

    headers = {
        "Authorization": f"Bearer {PARTNER_API_KEY}",
        "Accept": "application/json",
    }
    upstream_url = f"{PARTNER_API_BASE.rstrip('/')}/land-prices"

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(upstream_url, params=params, headers=headers)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail={"error": "UPSTREAM_CONNECT_ERROR", "message": str(exc)},
        )

    if resp.status_code != 200:
        raise HTTPException(
            status_code=resp.status_code if 400 <= resp.status_code < 500 else 502,
            detail={
                "error": "UPSTREAM_HTTP_ERROR",
                "status": resp.status_code,
                "url": str(resp.request.url),
                "body": resp.text[:400],
            },
        )

    return resp.json()