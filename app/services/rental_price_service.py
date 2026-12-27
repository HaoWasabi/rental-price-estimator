
from app.core.config import settings

from app.schemas.rental_price import (
    RoomType,
    RentalPriceRequest,
    RentalPriceResponse,
    PriceBreakdown
)


class RentalPriceService:

    ROOM_TYPE_COEFFICIENTS = {
        RoomType.STANDARD: 1.0,
        RoomType.STUDIO: 1.10,
        RoomType.MINI_APARTMENT: 1.15,
        RoomType.DORMITORY: 0.85
    }

    AMENITY_PRICES = {
        "hasAirConditioner": 300_000,
        "hasPrivateBathroom": 200_000,
        "hasKitchen": 200_000,
        "hasFurniture": 400_000,
        "hasBalcony": 150_000,
        "hasElevator": 150_000,
        "hasParking": 100_000
    }

    @staticmethod
    def round_price(value: float) -> int:
        unit = settings.PRICE_ROUNDING

        return int(
            round(value / unit) * unit
        )

    def calculate_amenities(self, room) -> int:

        return sum(
            price
            for field, price in self.AMENITY_PRICES.items()
            if getattr(room, field, False)
        )

    def calculate_floor_coefficient(self, room) -> float:

        # Giảm giá đối với tầng cao không có thang máy
        if not room.hasElevator and room.floor > 2:
            return max(
                0.85,
                1 - (room.floor - 2) * 0.03
            )

        return 1.0

    def estimate(
        self,
        request: RentalPriceRequest,
        land_price: float
    ) -> RentalPriceResponse:

        room = request.room

        # 1. Diện tích sử dụng quy đổi
        effective_area = room.area

        if room.hasMezzanine:
            effective_area += room.mezzanineArea * 0.5

        # 2. Giá trị đất thị trường ước tính
        market_land_price = (
            land_price * settings.MARKET_COEFFICIENT
        )

        # 3. Giá trị đất phân bổ cho phòng
        allocated_land_value = (
            market_land_price
            * room.area
            / (
                room.floors
                * settings.USABLE_RATIO
            )
        )

        # 4. Hệ số giá trị còn lại của công trình
        building_coefficient = max(
            0.5,
            1 - room.buildingAge * 0.015
        )

        # 5. Giá trị xây dựng
        construction_value = (
            effective_area
            * settings.CONSTRUCTION_COST
            / settings.USABLE_RATIO
            * building_coefficient
        )

        # 6. Tổng vốn đầu tư phân bổ
        total_investment = (
            allocated_land_value
            + construction_value
        )

        # 7. Giá thuê cơ bản
        base_rent = (
            total_investment
            * settings.ANNUAL_YIELD
            / (
                12
                * settings.OCCUPANCY_RATE
                * (1 - settings.OPERATING_COST_RATIO)
            )
        )

        # 8. Điều chỉnh theo loại phòng
        room_coefficient = (
            self.ROOM_TYPE_COEFFICIENTS[room.roomType]
        )

        # 9. Điều chỉnh theo tầng
        floor_coefficient = (
            self.calculate_floor_coefficient(room)
        )

        adjusted_rent = (
            base_rent
            * room_coefficient
            * floor_coefficient
        )

        # 10. Giá trị tiện ích
        amenity_price = self.calculate_amenities(room)

        # 11. Giá thuê cuối cùng
        estimated_price = (
            adjusted_rent + amenity_price
        )

        min_price = (
            estimated_price
            * (1 - settings.PRICE_MARGIN)
        )

        max_price = (
            estimated_price
            * (1 + settings.PRICE_MARGIN)
        )

        rounded_price = self.round_price(
            estimated_price
        )

        return RentalPriceResponse(
            estimatedPrice=rounded_price,

            minPrice=self.round_price(min_price),

            maxPrice=self.round_price(max_price),

            pricePerSquareMeter=round(
                rounded_price / room.area
            ),

            landPricePerSquareMeter=round(land_price),

            position=request.land.position,

            breakdown=PriceBreakdown(
                allocatedLandValue=round(
                    allocated_land_value
                ),
                constructionValue=round(
                    construction_value
                ),
                totalInvestment=round(
                    total_investment
                ),
                baseRent=round(base_rent),
                amenityPrice=amenity_price,
                adjustmentPrice=round(
                    adjusted_rent - base_rent
                )
            )
        )
