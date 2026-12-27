
from fastapi import APIRouter

from app.schemas.rental_price import (
    RentalPriceRequest,
    RentalPriceResponse
)

from app.services.land_price_service import (
    LandPriceService
)

from app.services.rental_price_service import (
    RentalPriceService
)


router = APIRouter(
    prefix="/api/v1/rental-price",
    tags=["Rental Price"]
)

land_price_service = LandPriceService()
rental_price_service = RentalPriceService()


@router.post(
    "/estimate",
    response_model=RentalPriceResponse,
    summary="Estimate monthly rental price"
)
async def estimate_rental_price(
    request: RentalPriceRequest
):

    # Bước 1: Thu thập giá đất
    land_price = await land_price_service.get_land_price(
        request.land
    )

    # Bước 2: Ước tính giá thuê
    result = rental_price_service.estimate(
        request=request,
        land_price=land_price
    )

    return result
