
from enum import Enum
from pydantic import BaseModel, Field, model_validator


class RoomType(str, Enum):
    STANDARD = "standard"
    STUDIO = "studio"
    MINI_APARTMENT = "mini_apartment"
    DORMITORY = "dormitory"


class LandPriceParams(BaseModel):
    landPriceYearRangeId: int = Field(default=3, gt=0)
    provinceId: int = Field(gt=0)
    wardId: int = Field(gt=0)
    streetId: int = Field(gt=0)

    landTypeId: int | None = None
    segmentId: int | None = None

    position: int = Field(default=1, ge=1, le=7)


class RoomParams(BaseModel):
    area: float = Field(gt=0, le=500)

    floors: int = Field(default=3, ge=1, le=50)
    floor: int = Field(default=1, ge=1)

    roomType: RoomType = RoomType.STANDARD
    buildingAge: int = Field(default=0, ge=0, le=100)

    hasAirConditioner: bool = False
    hasPrivateBathroom: bool = True
    hasKitchen: bool = False
    hasFurniture: bool = False
    hasBalcony: bool = False
    hasElevator: bool = False
    hasParking: bool = False

    hasMezzanine: bool = False
    mezzanineArea: float = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_room(self):
        if self.floor > self.floors:
            raise ValueError(
                "floor must not exceed floors"
            )

        if self.mezzanineArea > self.area:
            raise ValueError(
                "mezzanineArea must not exceed area"
            )

        if not self.hasMezzanine and self.mezzanineArea > 0:
            raise ValueError(
                "hasMezzanine must be true"
            )

        return self


class RentalPriceRequest(BaseModel):
    land: LandPriceParams
    room: RoomParams


class PriceBreakdown(BaseModel):
    allocatedLandValue: int
    constructionValue: int
    totalInvestment: int

    baseRent: int
    amenityPrice: int
    adjustmentPrice: int


class RentalPriceResponse(BaseModel):
    estimatedPrice: int
    minPrice: int
    maxPrice: int
    pricePerSquareMeter: int

    landPricePerSquareMeter: int
    position: int

    currency: str = "VND"
    period: str = "month"

    breakdown: PriceBreakdown

    modelVersion: str = "rule_based_v1.0"
    dataSource: str = "LuatVietnam"
    isMarketCalibrated: bool = False
