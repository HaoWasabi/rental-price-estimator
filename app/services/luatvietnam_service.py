import time

import httpx
from fastapi import HTTPException


class LuatVietnamLandPriceService:
    """Tra cứu danh mục và bảng giá đất từ API nội bộ của luatvietnam.vn."""

    FILTERS_URL = "https://luatvietnam.vn/khac/api/v1/land-prices/filters"
    ROWS_URL = "https://luatvietnam.vn/khac/api/v1/land-prices/rows"
    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
        "Referer": "https://luatvietnam.vn/bang-gia-dat.html",
        "X-Requested-With": "XMLHttpRequest",
    }
    POSITIONS = [f"VT{i}" for i in range(1, 8)]
    CACHE_TTL = 1800  # giây
    CACHE_MAX_ITEMS = 500

    def __init__(self):
        self._cache: dict[tuple, tuple[float, dict]] = {}

    # ===== HTTP + cache =====
    async def _get_json(self, url: str, params: dict) -> dict:
        key = (url, tuple(sorted(params.items())))
        cached = self._cache.get(key)
        if cached and time.monotonic() - cached[0] < self.CACHE_TTL:
            return cached[1]

        try:
            async with httpx.AsyncClient(
                timeout=30, follow_redirects=True
            ) as client:
                response = await client.get(
                    url, params=params, headers=self.HEADERS
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException:
            raise HTTPException(504, "LuatVietnam timeout")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 400:
                raise HTTPException(422, "Tham số tra cứu không hợp lệ.")
            raise HTTPException(
                502, f"LuatVietnam trả về {exc.response.status_code}"
            )
        except httpx.HTTPError:
            raise HTTPException(502, "Không kết nối được LuatVietnam")
        except ValueError:
            raise HTTPException(502, "LuatVietnam trả về dữ liệu không hợp lệ")

        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, dict):
            raise HTTPException(502, "LuatVietnam trả về dữ liệu không hợp lệ")

        if len(self._cache) >= self.CACHE_MAX_ITEMS:
            self._cache.clear()
        self._cache[key] = (time.monotonic(), data)
        return data

    @staticmethod
    def _options(items) -> list[dict]:
        return [
            {"id": item["id"], "name": str(item.get("name", "")).strip()}
            for item in (items or [])
            if isinstance(item, dict) and item.get("id")
        ]

    @staticmethod
    def _ensure_member(value: int, options: list[dict], message: str):
        if value not in {option["id"] for option in options}:
            raise HTTPException(422, message)

    # ===== Danh mục (cha → con) =====
    async def get_filters(
        self,
        year_range_id: int,
        province_id: int | None = None,
        locality_id: int | None = None,
    ) -> dict:
        if locality_id is not None and province_id is None:
            raise HTTPException(
                422, "Phải chọn tỉnh/thành trước khi chọn phường/xã (quận/huyện)."
            )

        base = await self._get_json(
            self.FILTERS_URL, {"landPriceYearRangeId": year_range_id}
        )
        periods = [
            {
                "id": p["landPriceYearRangeId"],
                "name": p.get("yearRangeName") or str(p["landPriceYearRangeId"]),
            }
            for p in base.get("periods") or []
            if p.get("landPriceYearRangeId")
        ]
        self._ensure_member(
            year_range_id, periods, "landPriceYearRangeId không hợp lệ."
        )

        # Giai đoạn 2026 dùng phường/xã, các giai đoạn cũ dùng quận/huyện
        locality_param = "wardId" if base.get("isPhase2026") else "districtId"
        provinces = self._options(base.get("provinces"))
        result = {
            "landPriceYearRangeId": year_range_id,
            "localityLabel": base.get("localityLabel") or "Phường/Xã",
            "localityParam": locality_param,
            "periods": periods,
            "provinces": provinces,
            "localities": [],
            "streets": [],
        }
        if province_id is None:
            return result

        self._ensure_member(
            province_id, provinces,
            "Tỉnh/thành không tồn tại trong giai đoạn đã chọn.",
        )
        by_province = await self._get_json(
            self.FILTERS_URL,
            {"landPriceYearRangeId": year_range_id, "provinceId": province_id},
        )
        result["localities"] = self._options(by_province.get("localities"))
        if locality_id is None:
            return result

        self._ensure_member(
            locality_id, result["localities"],
            f"{result['localityLabel']} không thuộc tỉnh/thành đã chọn.",
        )
        by_locality = await self._get_json(
            self.FILTERS_URL,
            {
                "landPriceYearRangeId": year_range_id,
                "provinceId": province_id,
                locality_param: locality_id,
            },
        )
        result["streets"] = self._options(by_locality.get("streets"))
        return result

    # ===== Bảng giá =====
    def _map_row(self, row: dict) -> dict:
        street = row.get("street") or {}
        ward = row.get("ward") or {}
        district = row.get("district") or {}
        province = row.get("province") or {}
        land_type = row.get("landType") or {}
        return {
            "landPriceId": row.get("landPriceId"),
            "province": province.get("provinceDesc") or province.get("provinceName") or "",
            "locality": (
                ward.get("wardDesc") or ward.get("wardName")
                or district.get("districtDesc") or district.get("districtName") or ""
            ),
            "streetId": row.get("streetId"),
            "street": street.get("streetDesc") or street.get("streetName") or "",
            "segment": row.get("distance") or "",
            "landTypeId": row.get("landTypeId"),
            "landType": land_type.get("landTypeName") or "",
            "prices": {
                key: row.get(f"vT{key[2:]}") or None
                for key in self.POSITIONS
            },
        }

    async def lookup(
        self,
        year_range_id: int,
        province_id: int,
        locality_id: int | None = None,
        street_id: int | None = None,
        page_index: int = 1,
        page_size: int = 20,
    ) -> dict:
        if street_id is not None and locality_id is None:
            raise HTTPException(
                422, "Phải chọn phường/xã (quận/huyện) trước khi chọn đường."
            )

        filters = await self.get_filters(year_range_id, province_id, locality_id)
        if street_id is not None:
            self._ensure_member(
                street_id, filters["streets"],
                f"Đường không thuộc {filters['localityLabel'].lower()} đã chọn.",
            )

        params = {
            "landPriceYearRangeId": year_range_id,
            "provinceId": province_id,
            "pageIndex": page_index,
            "pageSize": page_size,
        }
        if locality_id is not None:
            params[filters["localityParam"]] = locality_id
        if street_id is not None:
            params["streetId"] = street_id

        data = await self._get_json(self.ROWS_URL, params)
        page = data.get("landPricePage") or {}
        rows = page.get("data") or []
        return {
            "data": [self._map_row(row) for row in rows if isinstance(row, dict)],
            "pagination": {
                "currentPage": page.get("currentPage", page_index),
                "pageSize": page.get("pageSize", page_size),
                "totalPages": page.get("totalPages", 0),
                "totalCount": page.get("totalCount", len(rows)),
                "hasNextPage": bool(page.get("hasNextPage")),
            },
        }
