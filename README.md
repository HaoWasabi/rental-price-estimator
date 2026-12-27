# Rental Price Estimation API

API ước tính giá thuê phòng trọ hằng tháng dựa trên bảng giá đất nhà nước, diện tích và tiện nghi của phòng. Ứng dụng viết bằng FastAPI, có kèm trang playground để thử trực tiếp trên trình duyệt.

## Yêu cầu

- Python 3.12 (đã thử với 3.12.10)
- Kết nối Internet (tra cứu giá đất từ luatvietnam.vn và tải Tailwind CSS cho playground)

## Cài đặt

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env    # Windows CMD: copy .env.example .env
```

## Chạy ứng dụng

Chạy từ thư mục gốc của project (thư mục chứa `app/`):

```bash
uvicorn app.main:app --reload
```

| Đường dẫn | Mô tả |
| --- | --- |
| http://127.0.0.1:8000/playground | Giao diện thử tính giá thuê |
| http://127.0.0.1:8000/docs | Swagger UI |
| http://127.0.0.1:8000/health | Kiểm tra trạng thái |

Nếu gặp lỗi `Could not import module "main"`, kiểm tra lại bạn đã dùng `app.main:app` (không phải `main:app`) và đang đứng ở thư mục gốc.

## API

Hai endpoint dưới đây lấy dữ liệu từ luatvietnam.vn. Các cấp được chọn theo thứ tự cha → con: giai đoạn → tỉnh/thành → phường/xã (hoặc quận/huyện) → đường. Không được chọn cấp con khi chưa chọn cấp cha, và cấp con phải thuộc cấp cha. Nếu sai, API trả về 422.

`localityId` là ID phường/xã ở giai đoạn 2026, hoặc ID quận/huyện ở giai đoạn 2020-2025 và 2015-2019. ID tỉnh/thành cũng khác nhau giữa các giai đoạn. Ví dụ TP. HCM là `2` ở giai đoạn 2026 nhưng là `25` ở giai đoạn 2020-2025.

### `GET /api/v1/land-prices/filters`

Trả về danh sách tên để gợi ý. Mỗi cấp chỉ có dữ liệu khi đã truyền cấp cha.

| Tham số | Bắt buộc | Mặc định | Trả về thêm |
| --- | --- | --- | --- |
| `landPriceYearRangeId` | Không | `3` | `periods`, `provinces` |
| `provinceId` | Không | | `localities` |
| `localityId` | Không (cần `provinceId`) | | `streets` |

```
GET /api/v1/land-prices/filters?landPriceYearRangeId=3&provinceId=2&localityId=624
```

```json
{
  "landPriceYearRangeId": 3,
  "localityLabel": "Phường/Xã",
  "localityParam": "wardId",
  "periods": [{"id": 3, "name": "2026"}, {"id": 2, "name": "2020-2025"}],
  "provinces": [{"id": 2, "name": "Thành phố Hồ Chí Minh"}],
  "localities": [{"id": 624, "name": "Phường Bình Trị Đông"}],
  "streets": [{"id": 58738, "name": "TỈNH LỘ 10"}]
}
```

(Các danh sách trong ví dụ đã được rút gọn.)

### `GET /api/v1/land-prices/lookup`

Tra cứu bảng giá đất, có phân trang.

| Tham số | Bắt buộc | Mặc định | Ý nghĩa |
| --- | --- | --- | --- |
| `landPriceYearRangeId` | Không | `3` | Giai đoạn bảng giá |
| `provinceId` | Có | | Tỉnh/thành |
| `localityId` | Không | | Phường/xã hoặc quận/huyện |
| `streetId` | Không (cần `localityId`) | | Đường |
| `pageIndex` | Không | `1` | Trang |
| `pageSize` | Không | `20` | Số dòng mỗi trang (tối đa 100) |

```
GET /api/v1/land-prices/lookup?landPriceYearRangeId=3&provinceId=2&localityId=624&streetId=58738
```

```json
{
  "data": [
    {
      "landPriceId": 217288,
      "province": "Thành phố Hồ Chí Minh",
      "locality": "Phường Bình Trị Đông",
      "streetId": 58738,
      "street": "TỈNH LỘ 10",
      "segment": "NGÃ TƯ DA SÀ → 914 TỈNH LỘ 10",
      "landTypeId": 4,
      "landType": "Đất ở",
      "prices": {
        "VT1": 63500000, "VT2": 31750000, "VT3": 25400000, "VT4": 20320000,
        "VT5": null, "VT6": null, "VT7": null
      }
    }
  ],
  "pagination": {"currentPage": 1, "pageSize": 20, "totalPages": 1, "totalCount": 3, "hasNextPage": false}
}
```

Giá tính theo VND/m². `null` nghĩa là bảng giá không có vị trí đó. Kết quả lấy từ luatvietnam.vn được lưu trong bộ nhớ 30 phút.

### `POST /api/v1/rental-price/estimate`

Ước tính giá thuê. Endpoint này lấy giá đất từ service cấu hình ở `LAND_PRICE_API_URL` (mặc định `http://localhost:8001/api/v1/land-prices`), không phải từ luatvietnam.vn. Nếu service đó không chạy, API trả về lỗi 502.

```json
{
  "land": {
    "landPriceYearRangeId": 3,
    "provinceId": 2,
    "wardId": 624,
    "streetId": 58738,
    "position": 3
  },
  "room": {
    "area": 25,
    "floors": 3,
    "floor": 1,
    "roomType": "standard",
    "hasAirConditioner": true,
    "hasKitchen": true
  }
}
```

- `position`: vị trí đất, từ 1 đến 7 (VT1 đến VT7).
- `roomType`: `standard`, `studio`, `mini_apartment` hoặc `dormitory`.
- Các tiện nghi khác: `hasPrivateBathroom`, `hasFurniture`, `hasBalcony`, `hasElevator`, `hasParking`, `hasMezzanine` + `mezzanineArea`, `buildingAge`.

Mã lỗi thường gặp:

| Mã | Nguyên nhân |
| --- | --- |
| 404 | Không có giá "Đất ở" cho tham số đã nhập |
| 409 | Có nhiều đoạn đường, cần thêm `segmentId` |
| 422 | Dữ liệu đầu vào sai, hoặc không có giá ở vị trí đã chọn |
| 502 / 504 | Không gọi được Land Price API hoặc quá thời gian chờ |

## Playground

1. Chọn giai đoạn, rồi gõ tên tỉnh/thành, phường/xã và đường. Có thể gõ không dấu. Ô cấp con bị khóa cho tới khi chọn cấp cha. Xóa hoặc đổi cấp cha sẽ xóa các cấp con.
2. Chỉ tỉnh/thành là bắt buộc. Bỏ trống phường/xã hoặc tên đường để xem nhiều dòng giá hơn, rồi bấm **Tải thêm** để xem trang tiếp.
3. Bấm **Tra cứu giá đất** và chọn một dòng trong danh sách giá. Dòng "Đất ở" đầu tiên được chọn sẵn nếu có.
4. Chọn vị trí VT1 đến VT7 và nhập thông tin phòng. Giá thuê được tính lại ngay.

Playground tính giá thuê bằng JavaScript trên trình duyệt với cùng công thức, nhưng dùng các hằng số viết cứng trong `app/index.html`. Khi đổi giá trị trong `.env`, cần sửa `CONFIG` trong `app/index.html` để hai bên khớp nhau.

## Cấu hình

Xem `.env.example`. Mọi biến đều có giá trị mặc định trong `app/core/config.py`.

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `LAND_PRICE_API_URL` | `http://localhost:8001/api/v1/land-prices` | URL Land Price API |
| `LAND_PRICE_API_TIMEOUT` | `15` | Thời gian chờ (giây) |
| `MARKET_COEFFICIENT` | `1.3` | Hệ số quy đổi sang giá thị trường |
| `CONSTRUCTION_COST` | `6000000` | Chi phí xây dựng (VND/m²) |
| `ANNUAL_YIELD` | `0.06` | Lợi nhuận mong muốn mỗi năm |
| `OCCUPANCY_RATE` | `0.9` | Tỷ lệ lấp đầy |
| `OPERATING_COST_RATIO` | `0.1` | Tỷ lệ chi phí vận hành |
| `USABLE_RATIO` | `0.8` | Tỷ lệ diện tích sử dụng |
| `PRICE_MARGIN` | `0.15` | Biên độ giá min/max |
| `PRICE_ROUNDING` | `50000` | Làm tròn giá (VND) |

## Cấu trúc thư mục

```
app/
├── main.py                       # Khởi tạo FastAPI, route /health và /playground
├── index.html                    # Giao diện playground
├── api/v1/
│   ├── land_price.py             # GET /api/v1/land-prices/filters và /lookup
│   └── rental_price.py           # POST /api/v1/rental-price/estimate
├── core/config.py                # Đọc cấu hình từ .env
├── schemas/rental_price.py       # Model request/response
└── services/
    ├── luatvietnam_service.py    # Danh mục và bảng giá từ luatvietnam.vn
    ├── land_price_service.py     # Gọi Land Price API
    └── rental_price_service.py   # Công thức tính giá thuê
```

## Lưu ý

- Tra cứu dùng API nội bộ của luatvietnam.vn (`/khac/api/v1/land-prices/filters` và `/rows`). Đây không phải API công khai, nên có thể thay đổi hoặc bị chặn (lỗi 403) bất cứ lúc nào.
- Giá thuê là ước tính theo công thức, chưa hiệu chỉnh bằng dữ liệu thị trường (`isMarketCalibrated: false`).
- Không commit file `.env` lên git.
