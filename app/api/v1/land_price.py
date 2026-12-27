from fastapi import APIRouter, Query

from app.services.luatvietnam_service import (
    LuatVietnamLandPriceService
)

router = APIRouter(
    prefix="/api/v1/land-prices",
    tags=["Land Price"]
)

lookup_service = LuatVietnamLandPriceService()


@router.get(
    "/filters",
    summary="Danh mục giai đoạn, tỉnh/thành, phường/xã (quận/huyện), đường"
)
async def get_land_price_filters(
    landPriceYearRangeId: int = Query(3, gt=0),
    provinceId: int | None = Query(None, gt=0),
    localityId: int | None = Query(
        None, gt=0,
        description="ID phường/xã (giai đoạn 2026) hoặc quận/huyện (giai đoạn cũ)"
    ),
):
    return await lookup_service.get_filters(
        year_range_id=landPriceYearRangeId,
        province_id=provinceId,
        locality_id=localityId,
    )


@router.get(
    "/lookup",
    summary="Tra cứu bảng giá đất trực tiếp từ LuatVietnam"
)
async def lookup_land_prices(
    landPriceYearRangeId: int = Query(3, gt=0),
    provinceId: int = Query(..., gt=0),
    localityId: int | None = Query(
        None, gt=0,
        description="ID phường/xã (giai đoạn 2026) hoặc quận/huyện (giai đoạn cũ)"
    ),
    streetId: int | None = Query(None, gt=0),
    pageIndex: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
):
    return await lookup_service.lookup(
        year_range_id=landPriceYearRangeId,
        province_id=provinceId,
        locality_id=localityId,
        street_id=streetId,
        page_index=pageIndex,
        page_size=pageSize,
    )
