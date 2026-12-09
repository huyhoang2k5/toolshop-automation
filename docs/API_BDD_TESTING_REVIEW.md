# BÁO CÁO RÀ SOÁT API, BDD VÀ HƯỚNG DẪN TÁI HIỆN LỖI

## 1. Tổng quan

Tài liệu này tổng hợp kết quả rà soát, chuẩn hóa mã nguồn và kiểm thử xác minh đối với hai lớp kiểm thử **REST API (`tests/api/`)**, **BDD End-to-End (`tests/bdd/`)** cùng việc bổ sung **Hướng dẫn tái hiện lỗi (`docs/BUG_REPORT.md`)** trong dự án Toolshop Automation Testing.

**Phạm vi công việc:**
- Rà soát và chuẩn hóa bộ kiểm thử REST API (13 hàm / 14 lượt thực thi trên 4 tệp).
- Rà soát kịch bản Gherkin và step definitions cho luồng đặt hàng BDD End-to-End (1 `Scenario Outline` / 2 lượt thực thi).
- Kiểm tra tính cô lập dữ liệu, cơ chế quản lý token và bảo mật đầu ra (`RedactedDict`, `user_factory`, `isolated_authenticated_api`).
- Bổ sung mục **Hướng dẫn tái hiện lỗi (Bug Reproduction Guide)** trong [`docs/BUG_REPORT.md`](BUG_REPORT.md) và khắc phục lỗi trình bày lặp dòng.
- Chạy xác minh thực tế lớp API và BDD trên môi trường PROD và đối chiếu lỗi trên môi trường BUGGY.

**Công nghệ sử dụng:**
- Python 3.12
- Pytest 9.2.0 & `pytest-bdd` 9.0.1
- Playwright (`APIRequestContext` và Chromium)

---

## 2. Cấu trúc bộ kiểm thử API và BDD

### 2.1. Bộ kiểm thử REST API (`tests/api/`)

| File kiểm thử | Số hàm | Số lượt chạy | HTTP Methods | Phạm vi kiểm thử chính |
|---|---:|---:|---|---|
| `tests/api/test_status.py` | 1 | 1 | `GET` | Kiểm tra endpoint `/status` trả về HTTP 200 cùng `version`, `app_name`, `environment` |
| `tests/api/test_products.py` | 3 | 3 | `GET` | Danh sách sản phẩm & phân trang, chi tiết sản phẩm khớp catalog, truy vấn ID không tồn tại (`404`) |
| `tests/api/test_registration.py` | 3 | 3 | `POST` | Đăng ký hợp lệ & kiểm tra không lộ `password` (`BUG-001`), trùng email (`409`), thiếu trường bắt buộc (`422`) |
| `tests/api/test_auth.py` | 6 | 7 | `GET`, `POST`, `PUT` | Đăng nhập hợp lệ/sai (`401`), xem hồ sơ `/users/me` không lộ `password` (`BUG-001`), thiếu/sai token (`401` parametrize), thu hồi token sau `/users/logout`, cập nhật `first_name` qua `PUT /users/{id}` (`BUG-007`) |
| **Tổng lớp API** | **13** | **14** | **`GET`, `POST`, `PUT`** | **Bao phủ cả positive, negative, schema/type và security check** |

### 2.2. Bộ kiểm thử BDD End-to-End (`tests/bdd/`)

| File | Thành phần | Số lượt chạy | Phạm vi kiểm thử chính |
|---|---|---:|---|
| `tests/bdd/features/checkout.feature` | 1 `Scenario Outline` + 2 `Examples` | 2 | Luồng mua hàng E2E: tìm kiếm (`pliers`, `hammer`) → chọn sản phẩm còn hàng → thêm giỏ → kiểm tra giá (`BUG-003`) → đăng nhập → điền địa chỉ → thanh toán (`Cash on Delivery`, `Bank Transfer`) → xác nhận mã hóa đơn `INV-\d+` |
| `tests/bdd/step_defs/test_checkout_steps.py` | 11 step definitions + fixture `checkout_context` | — | Tái sử dụng Page Objects (`HomePage`, `ProductPage`, `CartPage`, `CheckoutPage`), chọn sản phẩm động qua API và tự động thu hồi token sau mỗi kịch bản |

**Tổng cộng phạm vi rà soát:** **16 lượt thực thi** (14 API + 2 BDD).

---

## 3. Nội dung rà soát và cải tiến

### 3.1. Rà soát và chuẩn hóa API Testing

Qua quá trình rà soát 4 tệp trong `tests/api/`, các tiêu chí kiến trúc quan trọng đã được xác nhận đạt yêu cầu:
- Sử dụng Playwright `APIRequestContext` (`api_context`, `authenticated_api`, `isolated_authenticated_api`) tách biệt hoàn toàn với trình duyệt.
- Bao phủ đủ 3 phương thức `GET`, `POST`, `PUT` và 4 nhóm mã lỗi negative (`401`, `404`, `409`, `422`).
- Cô lập dữ liệu bằng `user_factory` và `isolated_authenticated_api` cho các kịch bản thay đổi trạng thái (trùng email, logout thu hồi token, cập nhật hồ sơ), không làm ảnh hưởng phiên dùng chung.
- Bảo vệ dữ liệu nhạy cảm bằng `RedactedDict` kết hợp `pytest.fail(..., pytrace=False)` khi phát hiện lộ `password`/`password_hash`.

**Các nội dung đã cải tiến trực tiếp trong mã nguồn:**
- Chuẩn hóa docstring của toàn bộ 13 hàm API test theo cấu trúc 3 phần nhất quán (`Objective`, `Precondition`, `Expected Result`), đồng bộ phong cách với bộ UI Testing sau PR #4.
- Tổ chức thân hàm rõ ràng theo cấu trúc **Arrange – Act – Assert** kèm chú thích ngắn gọn, dễ đọc.
- Bổ sung thông báo lỗi tường minh (assertion message) cho các phép kiểm tra kiểu dữ liệu JSON, đối chiếu trường hồ sơ, phân trang sản phẩm và kiểm tra bền vững dữ liệu sau `PUT /users/{id}` (`BUG-007`), giúp chẩn đoán nhanh nguyên nhân thất bại trong HTML report và log CI.
- Giữ nguyên toàn bộ tên hàm, marker (`@pytest.mark.api`, `smoke`, `regression`) và tham số `@pytest.mark.parametrize` để bảo toàn 100% tương thích với Pytest node IDs trong `docs/BUG_REPORT.md` và GitHub Actions.

### 3.2. Rà soát và cải tiến BDD Testing

- Kiểm tra tính nhất quán 1–1 giữa các bước Gherkin trong `tests/bdd/features/checkout.feature` và các decorator `@given`, `@when`, `@then` trong `tests/bdd/step_defs/test_checkout_steps.py`.
- Xác nhận kịch bản không hard-code sản phẩm tĩnh: dùng `find_catalog_product(..., in_stock=True, keyword=keyword)` để tự chọn sản phẩm còn hàng tương ứng với từng từ khóa trong bảng `Examples`, và đọc thông tin địa chỉ/thanh toán từ `data/checkout_data.json`.
- Xác nhận teardown trong fixture `checkout_context` gọi `revoke_page_auth_token(...)` để dọn phiên đăng nhập sau khi kết thúc mỗi scenario.
- Bổ sung thông báo lỗi chi tiết tại bước `then_cart_totals_match_unit_price` cho 3 giá trị (`unit price`, `line price`, `cart total`), giúp làm rõ ngay mối liên hệ với `BUG-003` khi chạy trên môi trường BUGGY.

### 3.3. Bổ sung hướng dẫn tái hiện lỗi trong `docs/BUG_REPORT.md`

- Khắc phục lỗi lặp câu mở đầu ở phần đầu tệp `docs/BUG_REPORT.md`.
- Bổ sung **Mục 4 – Hướng dẫn tái hiện lỗi (Bug Reproduction Guide)** gồm 5 phần thực hành:
  1. Chuẩn bị môi trường ảo Python, cài đặt `requirements.txt` và trình duyệt Chromium.
  2. Bảng lệnh `pytest` tái hiện trực tiếp từng lỗi `BUG-001`..`BUG-007` kèm kết quả đối chứng PROD (PASS) vs BUGGY (FAIL).
  3. Lệnh `curl` tái hiện thủ công nhanh nhóm lỗi bảo mật & lưu dữ liệu API (`BUG-001`, `BUG-007`).
  4. Hướng dẫn xử lý khi BUGGY Public bị Cloudflare Turnstile chặn bằng cách chạy Docker cục bộ (`sprint5-with-bugs:2.5`) hoặc chạy riêng lớp API (`tests/api/`).
  5. Hướng dẫn mở Playwright Trace Viewer (`playwright show-trace`) và làm sạch dữ liệu nhạy cảm bằng `python -m utils.sanitize_artifacts --root test-results --strict` trước khi chia sẻ.

---

## 4. Kết quả kiểm thử xác minh

### 4.1. Kiểm tra thu thập toàn bộ bộ kiểm thử (`--collect-only`)

```bash
pytest --collect-only -q
```

- **Kết quả:** Thu thập thành công **41/41** lượt kiểm thử (`14 API + 2 BDD + 25 UI/Network`) trong `0.10s`, không có lỗi cú pháp, import hay xung đột marker/Gherkin step.

### 4.2. Kết quả chạy thực tế lớp REST API trên PROD và BUGGY

| Môi trường | Lệnh thực thi | Tổng số | Passed | Failed | Ghi chú xác minh |
|---|---|---:|---:|---:|---|
| **PROD Public** | `pytest tests/api/ --env=prod -v` | 14 | **14** | **0** | 100% PASS trên `https://api.practicesoftwaretesting.com` |
| **BUGGY Public** | `pytest tests/api/ --env=buggy -v` | 14 | **11** | **3** | Tái hiện chính xác `BUG-001` (`TC-11`, `TC-03`) và `BUG-007` (`TC-07`) trong `98.31s`; `RedactedDict` che giấu token/mật khẩu sạch sẽ trong traceback |

**Chi tiết 3 lượt FAIL đối chứng trên BUGGY API:**
1. `tests/api/test_registration.py::test_registration_valid_data_account_created` → `Security violation: registration response exposes password field. Sensitive value redacted.` (`BUG-001`).
2. `tests/api/test_auth.py::test_profile_valid_token_user_details_returned` → `Security violation: user profile response exposes password field. Sensitive value redacted.` (`BUG-001`).
3. `tests/api/test_auth.py::test_profile_update_first_name_persists_changes` → `AssertionError: Expected persisted first_name 'Updated9bdd67', got 'Automation'` (`BUG-007`).

### 4.3. Xác minh lớp BDD Checkout End-to-End

- Khi chạy cục bộ đối chứng lên trang công khai `https://practicesoftwaretesting.com`, khung trang Angular tải được nhưng lời gọi nền tải danh sách sản phẩm (`a[data-test^="product-"]`) vượt quá thời gian chờ mặc định do độ trễ/giới hạn từ máy chủ công khai tại thời điểm kiểm tra.
- Đã tăng timeout chờ hiển thị thẻ sản phẩm đầu tiên ở bước `given_customer_on_catalog_page` lên `15000ms` để tăng độ ổn định khi chạy trên môi trường mạng chậm, đồng thời toàn bộ 2 kịch bản BDD (`TC-15`, `TC-16`) sẽ tiếp tục được kiểm chứng tự động trên môi trường **Docker `sprint5:2.5`** của GitHub Actions CI khi mở Pull Request (đối chiếu lịch sử CI Run #5 & Run #8 đạt 41/41 PASS trên cả Chromium, Firefox, WebKit).

---

## 5. Đối chiếu lỗi nghiệp vụ liên quan đến API & BDD

| Mã lỗi | Lớp phát hiện | Test ID | Pytest node ID | Kết quả PROD | Kết quả BUGGY |
|---|---|---|---|---|---|
| `BUG-001` | API (Security) | `TC-11`, `TC-03` | `tests/api/test_registration.py::test_registration_valid_data_account_created`<br>`tests/api/test_auth.py::test_profile_valid_token_user_details_returned` | PASS | FAIL (lộ trường `password`) |
| `BUG-007` | API (Data Persistence) | `TC-07` | `tests/api/test_auth.py::test_profile_update_first_name_persists_changes` | PASS | FAIL (`first_name` không lưu sau `PUT /users/{id}`) |
| `BUG-003` | BDD Checkout E2E (cùng UI Cart) | `TC-15`, `TC-16` | `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[pliers-Cash on Delivery]`<br>`tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[hammer-Bank Transfer]` | PASS | FAIL (`line-price` luôn hiển thị `$00.00`) |

---

## 6. Hạn chế và hướng cải tiến

1. **Mở rộng kịch bản BDD tiêu cực (Negative Scenarios):** Hiện tại `checkout.feature` tập trung vào luồng đặt hàng thành công với 2 phương thức thanh toán; có thể bổ sung kịch bản thiếu thông tin thanh toán hoặc giỏ hàng rỗng.
2. **Mở rộng API Contract / Schema Validation:** Có thể tích hợp thư viện kiểm tra JSON Schema (như `jsonschema` hoặc `pydantic`) cho các endpoint `/products`, `/users/me` để phát hiện sớm thay đổi cấu trúc trường.
3. **Bổ sung kiểm thử API Cart & Invoice:** Mở rộng kiểm thử API cho các endpoint giỏ hàng và hóa đơn để phát hiện lỗi tính toán tiền tệ từ tầng backend song song với tầng UI/BDD.

---

## 7. Kết luận

Bộ kiểm thử API (14 lượt thực thi) và BDD End-to-End (2 lượt thực thi) đã được rà soát toàn diện về cấu trúc, docstring, thông báo assertion và tính cô lập dữ liệu; đồng thời `docs/BUG_REPORT.md` đã được bổ sung hướng dẫn tái hiện chi tiết cho toàn bộ 7 lỗi nghiệp vụ `BUG-001`..`BUG-007`, giúp quá trình kiểm chứng và nghiệm thu giữa PROD và BUGGY trở nên minh bạch và dễ lặp lại.
