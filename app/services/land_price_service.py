
import math
import httpx

from fastapi import HTTPException

from app.core.config import settings
from app.schemas.rental_price import LandPriceParams


class LandPriceService:

    async def get_land_price(
        self,
        params: LandPriceParams
    ) -> float:

        query_params = params.model_dump(
            exclude_none=True,
            exclude={"position"}
        )

        try:
            async with httpx.AsyncClient(
                timeout=settings.LAND_PRICE_API_TIMEOUT
            ) as client:

                response = await client.get(
                    settings.LAND_PRICE_API_URL,
                    params=query_params
                )

                response.raise_for_status()
                payload = response.json()

        except httpx.TimeoutException:
            raise HTTPException(
                status_code=504,
                detail="Land price API timeout"
            )

        except httpx.HTTPError:
            raise HTTPException(
                status_code=502,
                detail="Land price API unavailable"
            )

        except ValueError:
            raise HTTPException(
                status_code=502,
                detail="Invalid land price API response"
            )

        records = payload.get("data", [])

        if not isinstance(records, list):
            raise HTTPException(
                status_code=502,
                detail="Invalid land price data format"
            )

        # Chỉ sử dụng giá đất ở
        records = [
            record for record in records
            if record.get("landType", "")
            .strip().lower() == "đất ở"
        ]

        # Lọc đoạn đường nếu có
        if params.segmentId is not None:
            records = [
                record for record in records
                if record.get("segmentId") == params.segmentId
            ]

        if not records:
            raise HTTPException(
                status_code=404,
                detail="Residential land price not found"
            )

        # Không tự ý chọn đoạn đường đầu tiên
        if len(records) > 1:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "Multiple land price records found",
                    "required": "segmentId",
                    "segments": [
                        record.get("segmentId")
                        for record in records
                    ]
                }
            )

        record = records[0]

        position_key = f"VT{params.position}"

        price = record.get("prices", {}).get(
            position_key
        )

        try:
            price = float(price)

            if not math.isfinite(price) or price <= 0:
                raise ValueError()

        except (ValueError, TypeError):
            raise HTTPException(
                status_code=422,
                detail=f"Invalid or missing price for {position_key}"
            )

        return price
