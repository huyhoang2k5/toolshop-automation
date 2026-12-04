# Toolshop Automation Testing – Chuyên đề 4

> **Trạng thái kiểm chứng hiện tại:** Bộ kiểm thử đã đạt **41/41 PASSED** trên **PROD Chromium** (cả tuần tự và song song `-n 2`) và ghi nhận **30 PASSED, 11 FAILED (7 lỗi nghiệp vụ độc lập)** trên **BUGGY Chromium**. Cấu hình Docker Compose và GitHub Actions CI/CD đã triển khai đầy đủ ở mức mã nguồn/tĩnh, nhưng **chưa nghiệm thu runtime trên Docker local, GitHub Actions hosted runner, Firefox và WebKit**.

---

## 1. Giới thiệu dự án

- **Tên dự án:** Toolshop Automation Testing
- **Môn học:** Chuyên đề 4
- **Ứng dụng mục tiêu:** [Practice Software Testing (Toolshop)](https://practicesoftwaretesting.com)
- **Mục tiêu:** Xây dựng hệ thống kiểm thử tự động đa lớp (UI, API, Network Interception/Mock, BDD End-to-End) theo kiến trúc Page Object Model, bảo đảm tính cô lập dữ liệu kiểm thử, khả năng chạy song song và phát hiện hồi quy giữa môi trường chuẩn (`PROD`) và môi trường chứa lỗi (`BUGGY`).
- **Phạm vi kiểm thử (36 hàm/kịch bản gốc -> 41 lượt thực thi):**
  - **UI Testing thông thường:** 20 hàm test (23 lượt thực thi sau `@pytest.mark.parametrize`) bao phủ 6 nhóm chức năng.
  - **API Testing:** 13 hàm test (14 lượt thực thi sau `@pytest.mark.parametrize`) sử dụng Playwright `APIRequestContext`.
  - **Network Interception & Mock:** 2 test cases dùng `page.route()`.
  - **BDD Checkout End-to-End:** 1 `Scenario Outline` với 2 `Examples` (2 lượt thực thi) bằng `pytest-bdd`.
- **Công nghệ sử dụng:**
  - Ngôn ngữ & Framework: `Python 3.12`, `pytest`, `playwright` / `pytest-playwright`
  - Plugin hỗ trợ: `pytest-bdd`, `pytest-xdist`, `pytest-html`, `pytest-rerunfailures`, `python-dotenv`
  - Hạ tầng & CI/CD: `Docker Compose`, `GitHub Actions`
- **Hai môi trường kiểm thử:**
  - **PROD (chuẩn):** UI `https://practicesoftwaretesting.com` | API `https://api.practicesoftwaretesting.com` | `ROUTE_PREFIX=""`
  - **BUGGY (hồi quy lỗi):** UI `https://with-bugs.practicesoftwaretesting.com` | API `https://api-with-bugs.practicesoftwaretesting.com` | `ROUTE_PREFIX="/#"`

---

## 2. Thành viên và phân công

| Họ tên | MSSV | GitHub Username | Công việc thực tế |
|---|---|---|---|
| `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` |
| `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` |
| `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` | `CHỜ BỔ SUNG` |

*(Sẽ cập nhật đúng theo thông tin và phân công thực tế của các thành viên trong nhóm.)*

---

## 3. Kiến trúc dự án

Cây thư mục dự án (chỉ liệt kê các tệp được quản lý phiên bản từ repository sạch):

```text
toolshop-automation/
├── .github/
│   └── workflows/
│       └── ci.yml                       # GitHub Actions CI (PROD matrix & BUGGY regression)
├── data/
│   ├── checkout_data.json               # Dữ liệu địa chỉ thanh toán & phương thức thanh toán mẫu
│   ├── contact_data.json                # Dữ liệu biểu mẫu liên hệ hợp lệ
│   └── search_data.json                 # Bộ từ khóa tìm kiếm sản phẩm
├── docs/
│   ├── BUG_REPORT.md                    # Báo cáo chuẩn hóa 7 lỗi nghiệp vụ độc lập trên BUGGY
│   └── screenshots/
│       ├── BUG-001/                     # Bằng chứng BUG-001 (lộ password đăng ký API)
│       ├── BUG-002/                     # Bằng chứng BUG-002 (nút + không hoạt động)
│       ├── BUG-003/                     # Bằng chứng BUG-003 (line total giỏ hàng $00.00)
│       ├── BUG-004/                     # Bằng chứng BUG-004 (không xóa được sản phẩm)
│       ├── BUG-005/                     # Bằng chứng BUG-005 (sai First Name ở Profile)
│       ├── BUG-006/                     # Bằng chứng BUG-006 (Contact không nhận Subject)
│       └── BUG-007/                     # Bằng chứng JSON đã làm sạch cho BUG-007 (API update profile)
├── pages/
│   ├── __init__.py
│   ├── account_page.py                  # Page Object trang tài khoản & hồ sơ (/account, /account/profile)
│   ├── base_page.py                     # Lớp nền BasePage (navigate có ROUTE_PREFIX, title, url)
│   ├── cart_page.py                     # Page Object giỏ hàng (/checkout bước 1)
│   ├── checkout_page.py                 # Page Object quy trình thanh toán nhiều bước
│   ├── contact_page.py                  # Page Object biểu mẫu liên hệ (/contact)
│   ├── footer_component.py              # Component footer (liên kết GitHub mở tab mới)
│   ├── home_page.py                     # Page Object trang chủ, tìm kiếm, sắp xếp, slider giá
│   ├── login_page.py                    # Page Object trang đăng nhập (/auth/login)
│   └── product_page.py                  # Page Object trang chi tiết sản phẩm (/product/{id})
├── tests/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── test_auth.py                 # Kiểm thử API login, profile, phân quyền, logout, cập nhật
│   │   ├── test_products.py             # Kiểm thử API danh sách & chi tiết sản phẩm, 404
│   │   ├── test_registration.py         # Kiểm thử API đăng ký, trùng email (409), thiếu trường (422)
│   │   └── test_status.py               # Kiểm thử API /status
│   ├── bdd/
│   │   ├── __init__.py
│   │   ├── features/
│   │   │   └── checkout.feature         # Kịch bản Gherkin Scenario Outline đặt hàng E2E
│   │   └── step_defs/
│   │       ├── __init__.py
│   │       └── test_checkout_steps.py   # Step definitions tái sử dụng POM
│   └── ui/
│       ├── __init__.py
│       ├── test_account.py              # UI Storage State & hồ sơ tài khoản
│       ├── test_auth.py                 # UI đăng nhập, sai thông tin, đăng xuất
│       ├── test_cart.py                 # UI thêm giỏ, đổi số lượng, xóa sản phẩm
│       ├── test_contact.py              # UI form trống, gửi form hợp lệ + file 0 byte
│       ├── test_home.py                 # UI catalog, search, reset, sort, price slider, GitHub footer
│       ├── test_network.py              # Network interception (block ảnh, mock catalog rỗng)
│       └── test_product.py              # UI chi tiết sản phẩm, tăng/giảm SL, hết hàng
├── toolshop/
│   ├── .env.example                     # Biến môi trường mẫu cho Docker Compose Toolshop
│   └── docker-compose.yml               # Cấu hình chạy cục bộ Toolshop bằng Docker images chính thức
├── utils/
│   ├── __init__.py
│   ├── auth.py                          # Đăng ký, đăng nhập API, TokenSession, StorageStateManager
│   ├── catalog.py                       # Truy vấn động sản phẩm còn/hết hàng từ API
│   ├── config.py                        # Tải, ưu tiên và xác thực cấu hình đa môi trường
│   ├── data_factory.py                  # Sinh tài khoản/mật khẩu ngẫu nhiên cô lập và xử lý giá tiền
│   ├── data_loader.py                   # Đọc và kiểm tra schema JSON/CSV trong data/
│   ├── sanitize_artifacts.py            # Che secret trên trace/HTML/log trước khi upload CI artifact
│   ├── security.py                      # SecretStr & RedactedDict che mật khẩu/token trong traceback
│   └── wait_for_app.py                  # Polling chờ API/DB seed/UI sẵn sàng trong Docker & CI
├── .env.buggy.example                   # Cấu hình mẫu cho môi trường BUGGY
├── .env.example                         # Cấu hình mẫu cho môi trường PROD
├── .gitignore                           # Loại trừ môi trường ảo, .env thực, state, báo cáo & cache
├── conftest.py                          # Fixtures Pytest, --env CLI option, Storage State, user_factory
├── pytest.ini                           # Cấu hình pytest (testpaths, markers, tracing/screenshot)
├── README.md                            # Tài liệu hướng dẫn sử dụng dự án
└── requirements.txt                     # Danh sách thư viện Python cố định phiên bản
```

---

## 4. Hướng dẫn cài đặt từ repository sạch

### 4.1. Trên Windows (Command Prompt – CMD)

```cmd
git clone <URL_GITHUB_REPOSITORY>
cd toolshop-automation

python -m venv .venv
.venv\Scripts\activate.bat

python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium

copy .env.example .env
pip check
python -m pytest --collect-only -q
python -m pytest --env=prod -m smoke --browser chromium -v
python -m pytest --env=prod --browser chromium -v
```

### 4.2. Trên Linux / macOS (hoặc môi trường CI)

```bash
git clone <URL_GITHUB_REPOSITORY>
cd toolshop-automation

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install --with-deps chromium firefox webkit

cp .env.example .env
pip check
python -m pytest --collect-only -q
python -m pytest --env=prod -m smoke --browser chromium -v
python -m pytest --env=prod --browser chromium -v
```

> **Lưu ý cho môi trường sạch:** Bạn **không** cần có sẵn `.venv/`, `.env`, `storage_state`, cookie, token hay thư mục `reports/` khi clone repository. Tất cả tài khoản kiểm thử, JWT token và `storage_state` đều được fixture trong `conftest.py` tự động tạo mới theo phiên hoặc theo từng test case thông qua API `/users/register` và `/users/login`.

---

## 5. Cấu hình môi trường

Các biến môi trường chính (định nghĩa mẫu trong [`.env.example`](.env.example) và [`.env.buggy.example`](.env.buggy.example)):

| Biến | Ý nghĩa | Giá trị PROD mặc định | Giá trị BUGGY mặc định |
|---|---|---|---|
| `BASE_URL` | URL gốc giao diện web | `https://practicesoftwaretesting.com` | `https://with-bugs.practicesoftwaretesting.com` |
| `API_URL` | URL gốc REST API | `https://api.practicesoftwaretesting.com` | `https://api-with-bugs.practicesoftwaretesting.com` |
| `TEST_ENV` | Tên môi trường kiểm thử (`prod` hoặc `buggy`) | `prod` | `buggy` |
| `ROUTE_PREFIX` | Tiền tố routing của frontend (BUGGY dùng hash routing) | *(rỗng)* | `/#` |

### Thứ tự ưu tiên nạp cấu hình ([`utils/config.py`](utils/config.py))

1. **Khi truyền `--env=prod` trên dòng lệnh Pytest:**
   - Tìm tệp đầu tiên tồn tại theo thứ tự: `.env.prod` -> `.env` *(chỉ nhận nếu `TEST_ENV=prod`)* -> `.env.example`.
   - Sau đó, các biến môi trường của hệ điều hành / CI (`BASE_URL`, `API_URL`, `TEST_ENV`, `ROUTE_PREFIX`) sẽ ghi đè giá trị từ tệp (nếu `TEST_ENV` trong OS không xung đột với `--env=prod`).
2. **Khi truyền `--env=buggy` trên dòng lệnh Pytest:**
   - Tìm tệp đầu tiên tồn tại theo thứ tự: `.env.buggy` -> `.env` *(chỉ nhận nếu `TEST_ENV=buggy`)* -> `.env.buggy.example`.
   - Sau đó, biến môi trường của OS / CI sẽ ghi đè (nếu `TEST_ENV` trong OS không xung đột với `--env=buggy`).
3. **Khi không truyền `--env`:**
   - Đọc `.env` ở thư mục gốc (trừ khi `TEST_ENV` trong OS khác với `TEST_ENV` trong `.env`), sau đó áp dụng ghi đè từ OS.
4. **Bảo vệ chống chạy nhầm môi trường:** `load_app_config()` từ chối khởi chạy nếu `TEST_ENV=prod` trỏ vào host chứa `with-bugs` hoặc `TEST_ENV=buggy` trỏ vào `practicesoftwaretesting.com`. Nhờ đó bạn chuyển đổi qua lại giữa PROD và BUGGY chỉ bằng cờ `--env=prod` / `--env=buggy` mà **không phải sửa test code**.

---

## 6. Hướng dẫn chạy test

### 6.1. Các lệnh đã kiểm chứng thực tế (Chromium)

| Mục đích | Lệnh chạy |
|---|---|
| Kiểm tra collection toàn bộ suite | `python -m pytest --collect-only -q` |
| Chạy Smoke tests trên PROD | `python -m pytest --env=prod -m smoke --browser chromium -v` |
| Chạy toàn bộ suite trên PROD (tuần tự) | `python -m pytest --env=prod --browser chromium -v` |
| Chạy toàn bộ suite trên BUGGY (không rerun) | `python -m pytest --env=buggy --browser chromium -v` |
| Chỉ chạy nhóm UI tests | `python -m pytest --env=prod -m ui --browser chromium -v` |
| Chỉ chạy nhóm API tests | `python -m pytest --env=prod -m api -v` |
| Chỉ chạy nhóm Network Mock tests | `python -m pytest --env=prod -m mock --browser chromium -v` |
| Chỉ chạy nhóm BDD Checkout | `python -m pytest --env=prod -m bdd --browser chromium -v` |
| Chạy song song 2 worker với `pytest-xdist` | `python -m pytest --env=prod --browser chromium -n 2 -v` |
| Sinh báo cáo HTML self-contained, screenshot & trace khi FAIL | `python -m pytest --env=prod --browser chromium -n 2 --html=reports/local/report.html --self-contained-html --output=reports/local/artifacts -v` |
| Mở Playwright Trace Viewer cho tệp trace | `python -m playwright show-trace reports/local/artifacts/<thu-muc-test>/trace.zip` |

> **Ghi chú:** `pytest.ini` đã bật sẵn `--tracing=retain-on-failure` và `--screenshot=only-on-failure`, nên khi test thất bại Playwright sẽ tự động giữ lại ảnh chụp màn hình và `trace*.zip` trong thư mục `--output`.

### 6.2. Lệnh đa trình duyệt và Docker cục bộ (đã cấu hình, chưa nghiệm thu tại máy hiện tại)

| Hạng mục | Lệnh chạy | Trạng thái hiện tại |
|---|---|---|
| Chạy trên Firefox *(yêu cầu môi trường không bị TLS proxy chặn)* | `python -m pytest --env=prod --browser firefox -v` | **Chưa nghiệm thu** (bị chặn cục bộ bởi TLS/proxy sandbox) |
| Chạy trên WebKit *(yêu cầu môi trường không bị TLS proxy chặn)* | `python -m pytest --env=prod --browser webkit -v` | **Chưa nghiệm thu** (bị chặn cục bộ bởi TLS/proxy sandbox) |
| Khởi chạy Toolshop bằng Docker Compose cục bộ | `docker compose -f toolshop/docker-compose.yml --project-name toolshop up -d` | **Chưa nghiệm thu runtime** (máy phát triển chưa cài Docker Desktop/WSL2) |
| Khởi tạo DB & seed dữ liệu Docker | `docker compose -f toolshop/docker-compose.yml --project-name toolshop exec -T laravel-api php artisan migrate:fresh --seed --force` | **Chưa nghiệm thu runtime** |
| Chờ API/DB/UI Docker sẵn sàng | `python -m utils.wait_for_app --base-url http://localhost:4200 --api-url http://localhost:8091 --timeout 240 --interval 2` | Đã kiểm chứng logic bằng mock unit test; chưa kiểm chứng với Docker thật |
| Tắt và xóa volume Docker | `docker compose -f toolshop/docker-compose.yml --project-name toolshop down -v --remove-orphans` | **Chưa nghiệm thu runtime** |

> **Giới hạn cấu hình cổng Docker:** Image `testsmith/practice-software-testing-*-ui:2.5` biên dịch cứng `apiUrl: 'http://localhost:8091'` trong `src/environments/environment.ts`, vì vậy cổng API phía host được cố định tại `8091` trong [`toolshop/docker-compose.yml`](toolshop/docker-compose.yml).

---

## 7. Danh sách toàn bộ test cases (41 lượt thực thi)

### 7.1. API Testing (13 hàm test / 14 lượt thực thi)

| Test ID | Nhóm | Tên test | Mô tả & Kết quả mong đợi | Điều kiện tiên quyết & Dữ liệu | Marker | PROD | BUGGY | Bug ID |
|---|---|---|---|---|---|---|---|---|
| `TC-01` | API Auth | `tests/api/test_auth.py::test_login_valid_credentials_token_returned` | Gọi `POST /users/login` hợp lệ; mong đợi trả về chuỗi `access_token` không rỗng | Tài khoản đăng ký mới theo phiên (`registered_user`) | `api, smoke` | PASS | PASS | — |
| `TC-02` | API Auth | `tests/api/test_auth.py::test_login_invalid_credentials_access_denied` | Gọi `POST /users/login` bằng thông tin sai; mong đợi HTTP `401`, không có token | `build_invalid_login_payload()` (email/password ngẫu nhiên) | `api, regression` | PASS | PASS | — |
| `TC-03` | API Auth | `tests/api/test_auth.py::test_profile_valid_token_user_details_returned` | Gọi `GET /users/me` với Bearer token; mong đợi HTTP `200`, đúng profile, không lộ `password` | `authenticated_api`, `registered_user` | `api, regression` | PASS | FAIL | `BUG-001` |
| `TC-04` | API Auth | `tests/api/test_auth.py::test_profile_unauthenticated_or_invalid_token_unauthorized[missing-token]` | Gọi `GET /users/me` không gửi header Authorization; mong đợi HTTP `401` | API hoạt động (`api_context`) | `api, regression` | PASS | PASS | — |
| `TC-05` | API Auth | `tests/api/test_auth.py::test_profile_unauthenticated_or_invalid_token_unauthorized[invalid-token]` | Gọi `GET /users/me` với token giả; mong đợi HTTP `401` | Header `Bearer invalid.<hex>.token` | `api, regression` | PASS | PASS | — |
| `TC-06` | API Auth | `tests/api/test_auth.py::test_auth_logout_revokes_token_for_subsequent_requests` | Gọi `GET /users/me` (`200`), gọi `GET /users/logout` (`200`), rồi gọi lại `/users/me`; mong đợi bị từ chối `401` | Tài khoản cô lập `isolated_authenticated_api` | `api, regression` | PASS | PASS | — |
| `TC-07` | API Auth | `tests/api/test_auth.py::test_profile_update_first_name_persists_changes` | Gọi `PUT /users/{id}` đổi `first_name`, rồi kiểm `GET /users/me`; mong đợi `first_name` mới được lưu | `isolated_authenticated_api`; `first_name="Updated<hex>"` | `api, regression` | PASS | FAIL | `BUG-007` |
| `TC-08` | API Products | `tests/api/test_products.py::test_products_get_list_valid_structure_returned` | Gọi `GET /products`; mong đợi HTTP `200`, danh sách không rỗng, đủ kiểu dữ liệu phân trang | Catalog sẵn có | `api, smoke` | PASS | PASS | — |
| `TC-09` | API Products | `tests/api/test_products.py::test_products_get_detail_by_id_matches_catalog_item` | Lấy sản phẩm đầu từ `/products`, gọi `GET /products/{id}`; mong đợi khớp `id`, `name`, `price`, `brand`, `category` | Catalog không rỗng | `api, regression` | PASS | PASS | — |
| `TC-10` | API Products | `tests/api/test_products.py::test_products_get_detail_nonexistent_id_returns_not_found` | Gọi `GET /products/{missing_id}`; mong đợi HTTP `404` kèm `message` | Catalog sẵn có để xác định định dạng ID | `api, regression` | PASS | PASS | — |
| `TC-11` | API Registration | `tests/api/test_registration.py::test_registration_valid_data_account_created` | Gọi `POST /users/register` với dữ liệu hợp lệ; mong đợi `200`/`201`, khớp thông tin, không có `password` | `build_user_payload()` email/password ngẫu nhiên | `api, smoke` | PASS | FAIL | `BUG-001` |
| `TC-12` | API Registration | `tests/api/test_registration.py::test_registration_duplicate_email_conflict_rejected` | Đăng ký lại bằng email đã tồn tại; mong đợi HTTP `409` kèm danh sách lỗi `email` | Tài khoản cô lập từ `user_factory()` | `api, regression` | PASS | PASS | — |
| `TC-13` | API Registration | `tests/api/test_registration.py::test_registration_missing_required_fields_rejected` | Gửi payload chỉ có `email`; mong đợi HTTP `422` báo lỗi `first_name`, `last_name` | Payload thiếu trường bắt buộc | `api, regression` | PASS | PASS | — |
| `TC-14` | API Health | `tests/api/test_status.py::test_status_health_endpoint_valid_metadata_returned` | Gọi `GET /status`; mong đợi HTTP `200`, đủ `version`, `app_name`, `environment` | API hoạt động | `api, smoke` | PASS | PASS | — |

### 7.2. BDD Checkout End-to-End (1 Scenario Outline / 2 lượt thực thi)

| Test ID | Nhóm | Tên test | Mô tả & Kết quả mong đợi | Điều kiện tiên quyết & Dữ liệu | Marker | PROD | BUGGY | Bug ID |
|---|---|---|---|---|---|---|---|---|
| `TC-15` | BDD Checkout | `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[pliers-Cash on Delivery]` | Tìm `pliers` -> mở SP còn hàng -> thêm giỏ -> kiểm giá/SL -> đăng nhập -> nhập địa chỉ -> chọn `Cash on Delivery` -> xác nhận đơn `INV-\d+` và giỏ rỗng | `user_factory()`, `checkout_data.json` (`keyword="pliers"`, `Cash on Delivery`) | `bdd, ui, regression` | PASS | FAIL | `BUG-003` |
| `TC-16` | BDD Checkout | `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[hammer-Bank Transfer]` | Tìm `hammer` -> mở SP còn hàng -> thêm giỏ -> kiểm giá/SL -> đăng nhập -> nhập địa chỉ -> điền `Bank Transfer` -> xác nhận đơn `INV-\d+` và giỏ rỗng | `user_factory()`, `checkout_data.json` (`keyword="hammer"`, `Bank Transfer`) | `bdd, ui, regression` | PASS | FAIL | `BUG-003` |

### 7.3. UI Testing & Network Mock (22 hàm test / 25 lượt thực thi)

| Test ID | Nhóm | Tên test | Mô tả & Kết quả mong đợi | Điều kiện tiên quyết & Dữ liệu | Marker | PROD | BUGGY | Bug ID |
|---|---|---|---|---|---|---|---|---|
| `TC-17` | Account & Storage State | `tests/ui/test_account.py::test_account_saved_session_access_granted[chromium]` | Mở `/account` dùng `authenticated_page`; mong đợi tiêu đề `My account` hiển thị không cần login lại | `StorageStateManager` (`registered_user`) | `ui, smoke` | PASS | PASS | — |
| `TC-18` | Account & Profile | `tests/ui/test_account.py::test_account_profile_displays_registered_user_details[chromium]` | Mở `/account` -> Profile; mong đợi `email`, `first-name`, `last-name` khớp tài khoản đăng ký | `authenticated_page`, `registered_user` | `ui, regression` | PASS | FAIL | `BUG-005` |
| `TC-19` | Authentication | `tests/ui/test_auth.py::test_auth_login_valid_credentials_account_displayed[chromium]` | Đăng nhập UI bằng tài khoản cô lập; mong đợi chuyển `/account`, hiển thị `My account` và menu user | `user_factory()` | `ui, smoke` | PASS | PASS | — |
| `TC-20` | Authentication | `tests/ui/test_auth.py::test_auth_login_invalid_credentials_error_displayed[chromium-nonexistent-email]` | Đăng nhập UI với email không tồn tại; mong đợi báo `Invalid email or password`, giữ ở `/auth/login` | `build_invalid_login_payload()` | `ui, regression` | PASS | PASS | — |
| `TC-21` | Authentication | `tests/ui/test_auth.py::test_auth_login_invalid_credentials_error_displayed[chromium-wrong-password]` | Đăng nhập UI với email hợp lệ và mật khẩu sai ngẫu nhiên; mong đợi báo `Invalid email or password` | `user_factory()`, `generate_strong_password()` | `ui, regression` | PASS | PASS | — |
| `TC-22` | Authentication | `tests/ui/test_auth.py::test_auth_logout_clears_session_and_redirects_to_login[chromium]` | Đăng xuất từ menu tài khoản; mong đợi về `/auth/login`, hiện `Sign in`, truy cập `/account` bị đẩy về login | `isolated_authenticated_page` | `ui, regression` | PASS | PASS | — |
| `TC-23` | Shopping Cart | `tests/ui/test_cart.py::test_cart_add_product_correct_item_displayed[chromium]` | Thêm SP còn hàng vào giỏ -> mở giỏ; mong đợi tên, SL `1`, đơn giá, line total và cart total đều khớp | `in_stock_product` chọn động qua API | `ui, smoke` | PASS | FAIL | `BUG-003` |
| `TC-24` | Shopping Cart | `tests/ui/test_cart.py::test_cart_quantity_update_recalculates_line_and_total[chromium]` | Thêm SP vào giỏ -> đổi SL thành `2` + `Tab`; mong đợi line total và cart total bằng `2 * unit_price` | `in_stock_product` chọn động | `ui, regression` | PASS | FAIL | `BUG-003` |
| `TC-25` | Shopping Cart | `tests/ui/test_cart.py::test_cart_remove_product_clears_cart[chromium]` | Thêm SP vào giỏ -> bấm nút xóa; mong đợi dòng SP = `0`, badge = `0`, hiện thông báo giỏ rỗng | `in_stock_product` chọn động | `ui, regression` | PASS | FAIL | `BUG-004` |
| `TC-26` | Contact | `tests/ui/test_contact.py::test_contact_form_empty_submission_displays_required_errors[chromium]` | Mở `/contact` nhấn Send trống; mong đợi hiện lỗi `Subject is required`, `Message is required`, không báo thành công | Trang `/contact` sẵn sàng | `ui, regression` | PASS | PASS | — |
| `TC-27` | Contact (Upload 0B) | `tests/ui/test_contact.py::test_contact_form_valid_submission_with_empty_attachment_succeeds[chromium]` | Điền `contact_data.json` + đính kèm tệp `0` byte (`empty-attachment.txt`), gửi form; mong đợi hiện thông báo thành công | `contact_data.json`, tệp `tmp_path/empty-attachment.txt` (`0` byte) | `ui, smoke` | PASS | FAIL | `BUG-006` |
| `TC-28` | Product Listing | `tests/ui/test_home.py::test_home_product_catalog_products_displayed[chromium]` | Mở trang chủ; mong đợi danh sách sản phẩm hiển thị kèm tên khác rỗng và giá `> 0` | Storefront sẵn sàng | `ui, smoke` | PASS | PASS | — |
| `TC-29` | Search | `tests/ui/test_home.py::test_search_valid_keyword_matching_products_displayed[chromium-pliers]` | Tìm từ khóa `pliers`; mong đợi API `200`, toàn bộ tên SP hiển thị khớp từ khóa | `search_data.json` (`keyword="pliers"`) | `ui, regression` | PASS | PASS | — |
| `TC-30` | Search | `tests/ui/test_home.py::test_search_valid_keyword_matching_products_displayed[chromium-hammer]` | Tìm từ khóa `hammer`; mong đợi API `200`, toàn bộ tên SP hiển thị khớp từ khóa | `search_data.json` (`keyword="hammer"`) | `ui, regression` | PASS | PASS | — |
| `TC-31` | Search | `tests/ui/test_home.py::test_search_unknown_keyword_no_results_displayed[chromium]` | Tìm từ khóa không tồn tại `zzzznonexistenttool999`; mong đợi `0 products found` và 0 card | Catalog đã tải | `ui, regression` | PASS | PASS | — |
| `TC-32` | Search | `tests/ui/test_home.py::test_search_reset_restores_product_catalog[chromium]` | Sau khi tìm không thấy, bấm Reset; mong đợi ô tìm rỗng, ẩn caption, số card khôi phục về ban đầu | Catalog có `> 1` sản phẩm | `ui, regression` | PASS | PASS | — |
| `TC-33` | Filter & Sort | `tests/ui/test_home.py::test_sort_by_price_products_ordered_correctly[chromium-price-ascending]` | Chọn `price,asc`; mong đợi tên khớp API và giá tăng dần | Catalog đã tải | `ui, regression` | PASS | PASS | — |
| `TC-34` | Filter & Sort | `tests/ui/test_home.py::test_sort_by_price_products_ordered_correctly[chromium-price-descending]` | Chọn `price,desc`; mong đợi tên khớp API và giá giảm dần | Catalog đã tải | `ui, regression` | PASS | PASS | — |
| `TC-35` | Filter (Slider) | `tests/ui/test_home.py::test_price_slider_reduce_maximum_products_within_range[chromium]` | Nhấn `PageDown` trên `ngx-slider-max`; mong đợi `aria-valuenow` giảm và mọi giá SP nằm trong `[min, after]` | Catalog đã tải | `ui, regression` | PASS | PASS | — |
| `TC-36` | Footer (New Tab) | `tests/ui/test_home.py::test_footer_github_link_opens_new_tab_with_toolshop_repo[chromium]` | Click link GitHub ở footer; mong đợi mở tab mới tới repo chính thức, sau đó đóng tab sạch | Trang chủ có đúng 1 tab | `ui, regression` | PASS | PASS | — |
| `TC-37` | Network Mock | `tests/ui/test_network.py::test_network_block_images_catalog_remains_functional[chromium]` | Chặn `resource_type == 'image'` qua `page.route`; mong đợi có request bị chặn, catalog & trang chi tiết vẫn hoạt động bình thường | `page.route('**/*', ...)`, dọn bằng `page.unroute` | `ui, mock` | PASS | PASS | — |
| `TC-38` | Network Mock | `tests/ui/test_network.py::test_network_mock_empty_catalog_no_products_displayed[chromium]` | Intercept `{api_url}/products` trả về `data: [], total: 0`; mong đợi hết skeleton/loading, 0 card, ô search/sort vẫn hiển thị | `page.route(_is_catalog_request, ...)`, dọn bằng `page.unroute` | `ui, mock` | PASS | PASS | — |
| `TC-39` | Product Detail | `tests/ui/test_product.py::test_product_detail_selected_product_information_matches[chromium]` | Mở SP đầu từ trang chủ; mong đợi tên, giá, mô tả khác rỗng và SL mặc định `1` | Catalog có sẵn sản phẩm | `ui, smoke` | PASS | PASS | — |
| `TC-40` | Product Detail | `tests/ui/test_product.py::test_product_quantity_increase_decrease_value_updated[chromium]` | Bấm `+` (`1->2->3`) rồi `-` (`3->2->1`) và kiểm không nhỏ hơn `1` | `in_stock_product` (`stock >= 3`) | `ui, regression` | PASS | FAIL | `BUG-002` |
| `TC-41` | Product Detail | `tests/ui/test_product.py::test_product_out_of_stock_purchase_controls_disabled[chromium]` | Mở SP hết hàng; mong đợi hiện `Out of stock` và các nút mua/số lượng bị vô hiệu hóa | `out_of_stock_product` chọn động qua API | `ui, regression` | PASS | PASS | — |

---

## 8. Kết quả kiểm thử thực tế mới nhất (Giai đoạn 8)

| Đợt chạy | Lệnh | Kết quả thực tế | Thời gian | Ghi chú |
|---|---|---|---|---|
| Collection | `pytest --collect-only -q` | `41 tests collected` | `0.05s` | 0 lỗi, 0 warning |
| Smoke PROD (Chromium) | `pytest --env=prod -m smoke --browser chromium` | **10 passed, 31 deselected** | `30.87s` | Đạt 100% |
| Full PROD (Chromium, tuần tự) | `pytest --env=prod --browser chromium` | **41 passed**, 0 failed | `138.56s` | Đạt 100%, 0 warning |
| Full PROD (Chromium, `-n 2`) | `pytest --env=prod --browser chromium -n 2` | **41 passed**, 0 failed | `70.39s` | Xác nhận chạy song song ổn định |
| Full BUGGY (Chromium, `-n 2`) | `pytest --env=buggy --browser chromium -n 2` | **11 failed, 30 passed**, 0 error | `79.58s` | 11 lượt fail phản ánh **7 lỗi nghiệp vụ độc lập** |
| Firefox & WebKit | `pytest --browser firefox` / `webkit` | **Chưa nghiệm thu** | — | Bị chặn cục bộ bởi TLS proxy sandbox |

> **Giải thích số lượng failure trên BUGGY:** Có 11 lượt test fail trên BUGGY nhưng **không đồng nghĩa với 11 lỗi khác nhau** — trong đó `TC-11` và `TC-03` cùng phản ánh lỗi lộ `password` (`BUG-001`), còn `TC-23`, `TC-24`, `TC-15` và `TC-16` cùng bị lỗi `$00.00` line total (`BUG-003`). Tổng cộng có đúng **7 lỗi nghiệp vụ độc lập**.

---

## 9. CI/CD (GitHub Actions & Docker)

Workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) được thiết kế với các thành phần:
- **Triggers:** `push` vào `main`, `pull_request` vào `main`, và `workflow_dispatch` (có lựa chọn `buggy_target`: `docker` hoặc `public`).
- **Quyền tối thiểu & Concurrency:** `permissions: contents: read`; tự động hủy PR run cũ khi có commit mới.
- **Job `prod-cross-browser`:** Chạy trên `ubuntu-latest`, matrix `[chromium, firefox, webkit]` với `fail-fast: false`; khởi chạy Toolshop Docker `:2.5` (`sprint5`), chạy `php artisan migrate:fresh --seed --force`, chờ readiness qua `utils.wait_for_app`, cài Playwright kèm `--with-deps`, chạy toàn bộ 41 test với `-n 2 --reruns 1 --self-contained-html` (không dùng `continue-on-error`).
- **Job `buggy-regression`:** Chạy trên `ubuntu-latest` (`chromium`), **không bật `--reruns`**, gắn `continue-on-error: true` để theo dõi 7 lỗi đã biết mà không chặn pipeline chính. Hỗ trợ cả target `docker` (`sprint5-with-bugs:2.5` ổn định trước Cloudflare) lẫn `public` (`with-bugs.practicesoftwaretesting.com`).
- **Bảo mật & Dọn dẹp Artifact:** Bước `utils.sanitize_artifacts ... --strict` chạy trước khi upload; `actions/upload-artifact@v4` (`retention-days: 7`) **chỉ chạy khi bước sanitize thành công**, còn `docker compose ... down -v --remove-orphans` luôn chạy ở cuối (`if: always()`).

### Trạng thái kiểm chứng CI/CD

| Thành phần | Trạng thái |
|---|---|
| Cấu hình YAML (`ci.yml`, `docker-compose.yml`) | Đã kiểm tra cú pháp YAML + cấu trúc schema AST |
| Sanitizer trên artifact & mở lại trong Trace Viewer | Đã kiểm chứng trên bản sao 19 file trace BUGGY + 7 vector đối kháng |
| Docker Compose runtime thực tế | **Chưa nghiệm thu** (chưa có Docker Desktop/WSL2 trên máy phát triển) |
| GitHub Actions hosted run & `actionlint` | **Chưa nghiệm thu** (chưa có repo remote / lần chạy CI thật) |
| CI Badge & Ảnh minh họa Actions | `CHỜ BỔ SUNG` sau khi có workflow run đầu tiên trên GitHub |

*(Vị trí chờ bổ sung sau khi đẩy lên GitHub: Link workflow run, CI status badge, ảnh màn hình GitHub Actions overview, browser matrix `chromium`/`firefox`/`webkit` và danh sách artifact đã upload.)*

---

## 10. Báo cáo lỗi

Chi tiết toàn bộ **7 lỗi nghiệp vụ độc lập** kèm bước tái hiện, dữ liệu kiểm thử, test node ID và ảnh bằng chứng được lưu tại **[docs/BUG_REPORT.md](docs/BUG_REPORT.md)**:

1. **`BUG-001`:** API làm lộ trường `password` trong phản hồi JSON (`TC-11`, `TC-03`).
2. **`BUG-002`:** Nút tăng số lượng (`+`) trên trang sản phẩm không hoạt động (`TC-40`).
3. **`BUG-003`:** Line total trong giỏ hàng luôn hiển thị `$00.00` (`TC-23`, `TC-24`, `TC-15`, `TC-16`).
4. **`BUG-004`:** Không thể xóa sản phẩm khỏi giỏ hàng (`TC-25`).
5. **`BUG-005`:** Trang Profile hiển thị sai First Name – hoán đổi với Last Name (`TC-18`).
6. **`BUG-006`:** Form Contact không nhận Subject đã chọn (`TC-27`).
7. **`BUG-007`:** API cập nhật profile (`PUT /users/{id}`) trả thành công nhưng không lưu `first_name` mới (`TC-07`).

---

## 11. Bảo mật và Git ignore

Dự án sử dụng [`.gitignore`](.gitignore) để ngăn commit các tệp môi trường cục bộ và dữ liệu nhạy cảm:
- `.venv/`, `venv/`, `env/`, `__pycache__/`, `.pytest_cache/`: môi trường ảo và bộ nhớ đệm cục bộ (giảng viên tự tái tạo bằng `python -m venv .venv && pip install -r requirements.txt`).
- `.env`, `.env.*` *(ngoại trừ `.env.example` và `.env.buggy.example`)*, `toolshop/.env`: tệp cấu hình riêng theo máy.
- `.auth/`, `storage_state*.json`: tệp chứa JWT/session trình duyệt sinh ra lúc chạy test.
- `test-results/`, `playwright-report/`, `report.html`, `reports/`, `*.zip`: báo cáo runtime và raw trace có thể chứa payload mật khẩu, token hoặc cookie phiên.
- **Bảo vệ bổ sung trong code:** Mật khẩu sinh ngẫu nhiên và token được bọc trong `SecretStr` / `RedactedDict` ([`utils/security.py`](utils/security.py)); mọi CI artifact trước khi upload đều phải đi qua [`utils/sanitize_artifacts.py`](utils/sanitize_artifacts.py) với cờ `--strict` để xóa bỏ JWT, Bearer header, cookie, giá trị input mật khẩu và query/form secret.

---

## 12. Khai báo sử dụng AI

Trong quá trình phát triển và kiểm duyệt đồ án, nhóm có sử dụng các công cụ AI hỗ trợ (**ChatGPT** và **Antigravity**) trong các phạm vi sau:
- Phân tích yêu cầu đề bài và rà soát tiêu chí nghiệm thu.
- Hỗ trợ thiết kế kiến trúc Page Object Model, fixture cô lập tài khoản, cơ chế Storage State/TokenSession, Docker Compose và GitHub Actions workflow.
- Hỗ trợ triển khai, gỡ lỗi đồng bộ Playwright (`expect`, `expect_response`, Network Mock, `pytest-bdd`), viết tiện ích làm sạch artifact CI và rà soát bảo mật.
- Hỗ trợ tổng hợp và trình bày tài liệu (`README.md`, `docs/BUG_REPORT.md`) dựa trên số liệu chạy thực tế.

*(Mọi tuyên bố xác nhận rà soát mã nguồn của từng thành viên sẽ được nhóm tự kiểm tra và cập nhật tại mục Phân công khi hoàn thiện hồ sơ nhóm.)*
