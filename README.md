# Toolshop Automation Testing – Chuyên đề 4

[![Toolshop Automation CI](https://github.com/huyhoang2k5/toolshop-automation/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/huyhoang2k5/toolshop-automation/actions/workflows/ci.yml)

> **Trạng thái kiểm chứng hiện tại:** Hệ thống gồm **41 lượt kiểm thử tự động** chạy chung trên **PROD** và **BUGGY**. Trên GitHub Actions **Run #5** và **Run #8**, cả 3 trình duyệt **PROD (`chromium`, `firefox`, `webkit`)** đạt **41/41 PASSED**, còn **BUGGY Docker (`sprint5-with-bugs:2.5`)** tái hiện ổn định **30 PASSED, 11 FAILED (7 lỗi nghiệp vụ độc lập)**. Trên môi trường **BUGGY Public (`with-bugs.practicesoftwaretesting.com`)**, lượt chạy cục bộ Stage 9B.5 đạt **30 PASSED, 11 FAILED**, trong khi trên GitHub-hosted runner (Run #6, Run #7) lớp UI/BDD bị Cloudflare Turnstile chặn (`INFRASTRUCTURE FAILURE / BUGGY PUBLIC CI BLOCKED BY INFRASTRUCTURE`) còn toàn bộ 14 lượt API vẫn thực thi đầy đủ (`11 PASSED, 3 FAILED` tái hiện `BUG-001` và `BUG-007`).

---

## 1. Tổng quan dự án

- **Tên dự án:** Toolshop Automation Testing
- **Môn học:** Chuyên đề 4
- **Repository công khai:** <https://github.com/huyhoang2k5/toolshop-automation>
- **Ứng dụng mục tiêu:** [Practice Software Testing – Toolshop](https://practicesoftwaretesting.com)
- **Mục tiêu:** Xây dựng bộ kiểm thử tự động đa lớp (UI, REST API, Network Interception/Mock, BDD End-to-End) theo kiến trúc Page Object Model, bảo đảm tính cô lập dữ liệu kiểm thử theo phiên/test, chạy song song đa trình duyệt và phát hiện hồi quy giữa phiên bản chuẩn (`PROD`) và phiên bản chứa lỗi (`BUGGY`) bằng **cùng một test suite**.
- **Phạm vi kiểm thử (36 hàm/kịch bản gốc -> 41 lượt thực thi):**
  - **UI Testing thông thường:** 20 hàm test (**23 lượt thực thi** sau `@pytest.mark.parametrize`) bao phủ 6 nhóm chức năng nghiệp vụ.
  - **API Testing:** 13 hàm test (**14 lượt thực thi**) dùng Playwright `APIRequestContext`.
  - **Network Interception & Mock:** **2 test cases** sử dụng `page.route()`.
  - **BDD Checkout End-to-End:** 1 `Scenario Outline` với 2 `Examples` (**2 lượt thực thi**) bằng `pytest-bdd`.
- **Công nghệ sử dụng:**
  - Ngôn ngữ & lõi kiểm thử: `Python 3.12`, `Pytest`, `Playwright`, `Page Object Model (POM)`, `Pytest-BDD`, `APIRequestContext`.
  - Plugin báo cáo & thực thi: `pytest-html`, `pytest-xdist`, `pytest-rerunfailures`, `python-dotenv`.
  - CI/CD & Containerization: `Docker` / `Docker Compose`, `GitHub Actions`.
- **Hai môi trường kiểm thử:**
  - **PROD (chuẩn):** UI `https://practicesoftwaretesting.com` | API `https://api.practicesoftwaretesting.com` | `ROUTE_PREFIX=""` (trên CI sử dụng Docker `sprint5:2.5` tại `http://localhost:4200` / `http://localhost:8091`).
  - **BUGGY (hồi quy lỗi):** UI `https://with-bugs.practicesoftwaretesting.com` | API `https://api-with-bugs.practicesoftwaretesting.com` | `ROUTE_PREFIX="/#"` (mặc định trên CI; hỗ trợ tùy chọn Docker fallback `sprint5-with-bugs:2.5` qua `workflow_dispatch`).

---

## 2. Thành viên và phân công

| Thành viên | Công việc phụ trách |
|---|---|
| Lê Nguyễn Huy Hoàng | Thiết kế kiến trúc POM, xây dựng Fixture, cấu hình môi trường, triển khai GitHub Actions, Docker, tích hợp và kiểm thử toàn hệ thống. |
| Lê Minh Hưng | Xây dựng UI Testing, Data-driven Testing, Network Mocking, kiểm thử hồi quy và thu thập minh chứng lỗi giao diện. |
| Đoàn Việt Ân | Xây dựng API Testing, BDD Testing, phân tích lỗi, hoàn thiện BUG_REPORT, README và bảng Test Case. |

> **Xác nhận phân công và đóng góp thực tế trên GitHub:** Bảng trên ghi nhận phần việc được phân công theo thống nhất của nhóm. Trên nhánh `main` và tab Contributors của GitHub đã ghi nhận đầy đủ đóng góp commit/Pull Request thực tế từ cả **3 thành viên**: `huyhoang2k5` (PR #1–#3), `mmhung` (PR #4 — `feature/ui-testing-review`) và `doanvietan` (PR #5 — `docs/api-bdd-bug-review`). Tài liệu giữ nguyên phạm vi phân công và không tự suy đoán MSSV hay thông tin ngoài dữ liệu xác minh.

---

## 3. Cấu trúc thư mục

Danh sách **82 tệp được quản lý trong Git** (64 tệp mã nguồn/cấu hình qua PR #1–#2, 16 ảnh minh chứng CI/GitHub ở PR #3, [`docs/UI_TESTING_REVIEW.md`](docs/UI_TESTING_REVIEW.md) ở PR #4 và [`docs/API_BDD_TESTING_REVIEW.md`](docs/API_BDD_TESTING_REVIEW.md) ở PR #5):

```text
toolshop-automation/
├── .github/
│   └── workflows/
│       └── ci.yml                               # Workflow GitHub Actions (PROD matrix & BUGGY public/docker)
├── data/
│   ├── checkout_data.json                       # Dữ liệu thanh toán mẫu cho BDD End-to-End
│   ├── contact_data.json                        # Dữ liệu biểu mẫu liên hệ hợp lệ
│   └── search_data.json                         # Bộ từ khóa tìm kiếm sản phẩm
├── docs/
│   ├── API_BDD_TESTING_REVIEW.md              # Báo cáo rà soát API (14) & BDD (2) (bổ sung từ PR #5)
│   ├── BUG_REPORT.md                            # Báo cáo chuẩn hóa 7 lỗi nghiệp vụ độc lập & hướng dẫn tái hiện
│   ├── UI_TESTING_REVIEW.md                     # Báo cáo rà soát UI Testing (25 lượt) (bổ sung từ PR #4)
│   └── screenshots/
│       ├── BUG-001/ ... BUG-007/                # Ảnh & JSON đã làm sạch minh họa 7 lỗi nghiệp vụ
│       ├── ci/                                  # Ảnh GitHub Actions runs, pytest-html, Cloudflare & Trace Viewer
│       └── github/                              # Ảnh Pull Requests đã merge (#1, #2) trên GitHub
├── pages/
│   ├── __init__.py
│   ├── account_page.py                          # Page Object /account và /account/profile
│   ├── base_page.py                             # Lớp nền xử lý ROUTE_PREFIX và thao tác điều hướng chung
│   ├── cart_page.py                             # Page Object giỏ hàng (/checkout bước 1)
│   ├── checkout_page.py                         # Page Object quy trình thanh toán nhiều bước
│   ├── contact_page.py                          # Page Object biểu mẫu liên hệ (/contact)
│   ├── footer_component.py                      # Component footer (liên kết GitHub mở tab mới)
│   ├── home_page.py                             # Page Object trang chủ, tìm kiếm, sắp xếp, price slider
│   ├── login_page.py                            # Page Object đăng nhập (/auth/login)
│   └── product_page.py                          # Page Object chi tiết sản phẩm (/product/{id})
├── tests/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── test_auth.py                         # Kiểm thử API login, profile, phân quyền, logout, update
│   │   ├── test_products.py                     # Kiểm thử API danh sách, chi tiết sản phẩm, 404
│   │   ├── test_registration.py                 # Kiểm thử API đăng ký, trùng email 409, thiếu trường 422
│   │   └── test_status.py                       # Kiểm thử API /status
│   ├── bdd/
│   │   ├── __init__.py
│   │   ├── features/
│   │   │   └── checkout.feature                 # Kịch bản Gherkin Scenario Outline đặt hàng E2E
│   │   └── step_defs/
│   │       ├── __init__.py
│   │       └── test_checkout_steps.py           # Step definitions pytest-bdd tái sử dụng POM
│   └── ui/
│       ├── __init__.py
│       ├── test_account.py                      # UI Storage State & thông tin hồ sơ tài khoản
│       ├── test_auth.py                         # UI đăng nhập, báo lỗi sai mật khẩu/email, đăng xuất
│       ├── test_cart.py                         # UI thêm giỏ, cập nhật số lượng, xóa sản phẩm
│       ├── test_contact.py                      # UI submit form trống & form hợp lệ kèm file 0 byte
│       ├── test_home.py                         # UI catalog, search, reset, sort, price slider, footer tab mới
│       ├── test_network.py                      # Network interception: block ảnh & mock catalog rỗng
│       └── test_product.py                      # UI chi tiết sản phẩm, tăng/giảm số lượng, hết hàng
├── toolshop/
│   ├── .env.example                             # Biến môi trường mẫu cho Docker Compose Toolshop
│   ├── docker-compose.yml                       # Docker Compose chạy Toolshop local/CI (mariadb, laravel-api, web, angular-ui)
│   └── nginx/
│       └── default.conf                         # Cấu hình Nginx multi-arch (bổ sung từ PR #1)
├── utils/
│   ├── __init__.py
│   ├── auth.py                                  # API register/login/logout, TokenSession, StorageStateManager
│   ├── catalog.py                               # Truy vấn sản phẩm còn/hết hàng động từ API
│   ├── ci_diagnostics.py                        # Phân loại lỗi hạ tầng vs lỗi nghiệp vụ cho CI (bổ sung từ PR #2)
│   ├── config.py                                # Nạp, ưu tiên và bảo vệ cấu hình PROD/BUGGY
│   ├── data_factory.py                          # Sinh dữ liệu tài khoản/mật khẩu ngẫu nhiên cô lập và xử lý tiền tệ
│   ├── data_loader.py                           # Đọc và kiểm tra schema JSON/CSV trong data/
│   ├── sanitize_artifacts.py                    # Che giấu token/mật khẩu/cookie trên trace/HTML/log (--strict)
│   ├── security.py                              # SecretStr & RedactedDict che dữ liệu nhạy cảm trong traceback
│   └── wait_for_app.py                          # Chờ Docker/public API + UI sẵn sàng, phân loại DNS/TLS/HTTP/Cloudflare
├── .env.buggy.example                           # Cấu hình mẫu cho BUGGY
├── .env.example                                 # Cấu hình mẫu cho PROD
├── .gitignore                                   # Loại trừ tệp môi trường riêng, venv và kết quả runtime
├── conftest.py                                  # Fixtures Pytest, --env CLI option, Storage State, user_factory
├── pytest.ini                                   # Cấu hình pytest (markers, tracing=retain-on-failure, screenshot=only-on-failure)
├── README.md                                    # Tài liệu hướng dẫn và nghiệm thu dự án
└── requirements.txt                             # Danh sách thư viện Python cố định phiên bản
```

> **Các thư mục/tệp bị [`.gitignore`](.gitignore) loại trừ khỏi GitHub (không phân phối trong repo):** `.venv/`, `.env`, `.env.prod`, `.env.buggy`, `.auth/`, `storage_state*.json`, `reports/`, `test-results/`, `playwright-report/`, `report.html`, `*.zip`, `__pycache__/`. Nhờ đó không có token, mật khẩu hay báo cáo thô nào bị đẩy lên GitHub.

---

## 4. Hướng dẫn cài đặt và chạy trên máy mới

### 4.1. Yêu cầu hệ thống
- `Python 3.12` (khớp với môi trường phát triển và CI `3.12.16`), `pip` và `Git`.
- Kết nối internet để cài gói Python, tải trình duyệt Playwright và truy cập Toolshop public (hoặc chạy Docker Compose nếu kiểm thử nội bộ).

### 4.2. Clone repository, tạo môi trường ảo và cài đặt phụ thuộc

**Trên Windows (Command Prompt / PowerShell):**
```cmd
git clone https://github.com/huyhoang2k5/toolshop-automation.git
cd toolshop-automation

python -m venv .venv
.venv\Scripts\activate.bat

python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install chromium firefox webkit

copy .env.example .env
pip check
python -m pytest --collect-only -q
```

**Trên Linux / macOS:**
```bash
git clone https://github.com/huyhoang2k5/toolshop-automation.git
cd toolshop-automation

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
python -m playwright install --with-deps chromium firefox webkit

cp .env.example .env
pip check
python -m pytest --collect-only -q
```

### 4.3. Quản lý cấu hình và cơ chế tự tạo tài khoản/Storage State
- Tệp cấu hình mẫu: [`.env.example`](.env.example) (`PROD`) và [`.env.buggy.example`](.env.buggy.example) (`BUGGY`). Người dùng có thể giữ `.env` mặc định hoặc truyền trực tiếp `--env=prod` / `--env=buggy` khi chạy `pytest`. Module [`utils/config.py`](utils/config.py) chặn việc chạy nhầm môi trường nếu `TEST_ENV=prod` trỏ vào host `with-bugs` hoặc ngược lại.
- **Không dùng tài khoản cố định của thành viên nhóm:** Toàn bộ tài khoản kiểm thử, JWT token và Playwright `storage_state` đều do fixture trong [`conftest.py`](conftest.py) tự động khởi tạo thông qua `user_factory`, `registered_user`, `token_session` và `StorageStateManager` ([`utils/auth.py`](utils/auth.py)), đồng thời thu hồi token ở bước teardown nên người chấm chỉ cần clone về là chạy được ngay.

### 4.4. Các lệnh chạy kiểm thử đã kiểm chứng với cấu hình thực tế

| Mục đích | Lệnh chạy |
|---|---|
| Kiểm tra collection đủ 41 test | `python -m pytest --collect-only -q` |
| Chạy toàn bộ suite trên **PROD** | `python -m pytest --env=prod --browser chromium -v` |
| Chạy toàn bộ suite trên **BUGGY** (không `--reruns`) | `python -m pytest --env=buggy --browser chromium -v` |
| Chạy nhóm **Smoke** (`10` lượt) | `python -m pytest --env=prod -m smoke --browser chromium -v` |
| Chạy nhóm **API** (`14` lượt) | `python -m pytest --env=prod -m api -v` |
| Chạy nhóm **Network Mock** (`2` lượt) | `python -m pytest --env=prod -m mock --browser chromium -v` |
| Chạy nhóm **BDD Checkout** (`2` lượt) | `python -m pytest --env=prod -m bdd --browser chromium -v` |
| Chạy theo từng trình duyệt (`chromium` / `firefox` / `webkit`) | `python -m pytest --env=prod --browser firefox -v` |
| Chạy song song 2 worker (`pytest-xdist`) | `python -m pytest --env=prod --browser chromium -n 2 -v` |
| Xuất báo cáo HTML self-contained & artifact lỗi | `python -m pytest --env=prod --browser chromium -n 2 --html=reports/local/report.html --self-contained-html --output=reports/local/artifacts -v` |
| Mở Playwright Trace Viewer từ file `trace*.zip` | `python -m playwright show-trace reports/local/artifacts/<ten-thu-muc-test>/trace.zip` |

> **Lưu ý về trình duyệt cục bộ:** [`pytest.ini`](pytest.ini) bật sẵn `--tracing=retain-on-failure` và `--screenshot=only-on-failure`. Nếu máy cục bộ nằm sau TLS proxy chặn `firefox`/`webkit`, có thể chạy cross-browser đầy đủ trên Docker hoặc thông qua GitHub Actions matrix.

---

## 5. Bảng test case đầy đủ (41 lượt thực thi)

Tổng cộng **41 lượt thực thi**: **14 API** (`TC-01`..`TC-14`), **2 BDD** (`TC-15`..`TC-16`), **23 UI** (`TC-17`..`TC-36`, `TC-39`..`TC-41`) và **2 Network Mock** (`TC-37`..`TC-38`). Mọi `Test ID` và `Pytest Node ID` đều khớp 1:1 với `pytest --collect-only -q` và [`docs/BUG_REPORT.md`](docs/BUG_REPORT.md).

### 5.1. API Testing (13 hàm test / 14 lượt thực thi)

| Test ID | Chức năng | Pytest Node ID | Mô tả | Các bước thực hiện | Dữ liệu đầu vào | Kết quả mong đợi | Bug ID |
|---|---|---|---|---|---|---|---|
| `TC-01` | Đăng nhập API | `tests/api/test_auth.py::test_login_valid_credentials_token_returned` | Đăng nhập bằng tài khoản hợp lệ qua API | 1. Tạo user mới bằng `registered_user`.<br>2. Gửi `POST /users/login` với email/password vừa tạo.<br>3. Kiểm tra HTTP status và payload. | Email & mật khẩu ngẫu nhiên theo phiên (`registered_user`) | HTTP `200`, trả về `access_token` khác rỗng và `token_type` hợp lệ. | — |
| `TC-02` | Đăng nhập API (Negative) | `tests/api/test_auth.py::test_login_invalid_credentials_access_denied` | Từ chối đăng nhập khi sai thông tin xác thực | 1. Sinh payload email/password sai ngẫu nhiên.<br>2. Gửi `POST /users/login`.<br>3. Kiểm tra mã lỗi và thân phản hồi. | `build_invalid_login_payload()` | HTTP `401`, không trả về `access_token`. | — |
| `TC-03` | Hồ sơ người dùng API | `tests/api/test_auth.py::test_profile_valid_token_user_details_returned` | Truy xuất hồ sơ `/users/me` với Bearer token | 1. Đăng nhập lấy Bearer token (`authenticated_api`).<br>2. Gửi `GET /users/me`.<br>3. Kiểm tra thông tin user và rà soát trường nhạy cảm. | Bearer token của `registered_user` | HTTP `200`, đúng `email`, `first_name`, `last_name` và **không lộ** `password` / `password_hash`. | `BUG-001` |
| `TC-04` | Phân quyền API (thiếu token) | `tests/api/test_auth.py::test_profile_unauthenticated_or_invalid_token_unauthorized[missing-token]` | Từ chối `/users/me` khi không gửi header Authorization | 1. Dùng `api_context` chưa xác thực.<br>2. Gửi `GET /users/me` không có header `Authorization`. | Không có token | HTTP `401` Unauthorized. | — |
| `TC-05` | Phân quyền API (token giả) | `tests/api/test_auth.py::test_profile_unauthenticated_or_invalid_token_unauthorized[invalid-token]` | Từ chối `/users/me` khi gửi token không hợp lệ | 1. Gửi `GET /users/me` với header `Authorization: Bearer <invalid>`.<br>2. Kiểm tra mã HTTP phản hồi. | `Bearer invalid.<hex>.token` | HTTP `401` Unauthorized. | — |
| `TC-06` | Đăng xuất & thu hồi token API | `tests/api/test_auth.py::test_auth_logout_revokes_token_for_subsequent_requests` | Xác nhận `/users/logout` vô hiệu hóa token cho các request tiếp theo | 1. Gọi `GET /users/me` bằng `isolated_authenticated_api`.<br>2. Gọi `GET /users/logout`.<br>3. Gọi lại `GET /users/me` với cùng token. | Tài khoản cô lập `isolated_authenticated_api` | Trước logout trả `200`; sau logout mọi request dùng lại token cũ bị từ chối `401`. | — |
| `TC-07` | Cập nhật hồ sơ API | `tests/api/test_auth.py::test_profile_update_first_name_persists_changes` | Cập nhật `first_name` qua `PUT /users/{id}` và kiểm tra độ bền dữ liệu | 1. Lấy thông tin user cô lập hiện tại.<br>2. Gửi `PUT /users/{id}` với `first_name="Updated<hex>"`.<br>3. Gửi `GET /users/me` để kiểm tra lại. | `first_name="Updated<hex>"` kèm hồ sơ hợp lệ | `PUT` trả `200`; `GET /users/me` sau đó trả về `first_name` bằng giá trị mới vừa cập nhật. | `BUG-007` |
| `TC-08` | Danh sách sản phẩm API | `tests/api/test_products.py::test_products_get_list_valid_structure_returned` | Kiểm tra endpoint `GET /products` trả về cấu trúc phân trang hợp lệ | 1. Gửi `GET /products`.<br>2. Kiểm tra HTTP `200`, `data` là danh sách khác rỗng và kiểu dữ liệu `id`, `name`, `price`. | Danh mục sản phẩm sẵn có | HTTP `200`, có mảng `data`, đủ trường bắt buộc với kiểu dữ liệu chuẩn. | — |
| `TC-09` | Chi tiết sản phẩm API | `tests/api/test_products.py::test_products_get_detail_by_id_matches_catalog_item` | Kiểm tra `GET /products/{id}` trả đúng dữ liệu sản phẩm | 1. Lấy phần tử đầu từ `GET /products`.<br>2. Gửi `GET /products/{id}`.<br>3. Đối chiếu `id`, `name`, `price`, `brand`, `category`. | ID sản phẩm đầu tiên trong catalog | HTTP `200`, dữ liệu chi tiết trùng khớp với phần tử catalog. | — |
| `TC-10` | Chi tiết sản phẩm API (404) | `tests/api/test_products.py::test_products_get_detail_nonexistent_id_returns_not_found` | Kiểm tra `GET /products/{id}` trả về 404 khi ID không tồn tại | 1. Truy vấn `/products` để xác định định dạng ID.<br>2. Gửi `GET /products/{nonexistent_id}`. | ID không tồn tại cùng định dạng | HTTP `404` kèm thông báo `message`. | — |
| `TC-11` | Đăng ký tài khoản API | `tests/api/test_registration.py::test_registration_valid_data_account_created` | Đăng ký tài khoản hợp lệ qua `POST /users/register` | 1. Sinh payload khách hàng mới hợp lệ.<br>2. Gửi `POST /users/register`.<br>3. Kiểm tra HTTP `201`/`200`, dữ liệu user và kiểm tra không lộ mật khẩu. | `build_user_payload()` email/password ngẫu nhiên | Tài khoản được tạo thành công, phản hồi khớp dữ liệu đầu vào và **không chứa** `password` / `password_hash`. | `BUG-001` |
| `TC-12` | Đăng ký trùng email API (Negative) | `tests/api/test_registration.py::test_registration_duplicate_email_conflict_rejected` | Từ chối đăng ký khi email đã tồn tại trên hệ thống | 1. Tạo user bằng `user_factory()`.<br>2. Gửi lại `POST /users/register` với chính email đó. | Email của tài khoản vừa tạo | HTTP `409` Conflict (hoặc lỗi validation email trùng) kèm thông báo lỗi trường `email`. | — |
| `TC-13` | Đăng ký thiếu trường API (Negative) | `tests/api/test_registration.py::test_registration_missing_required_fields_rejected` | Từ chối đăng ký khi thiếu các trường bắt buộc | 1. Tạo payload tối thiểu chỉ có `email`.<br>2. Gửi `POST /users/register`. | Payload thiếu `first_name`, `last_name`, `password`, ... | HTTP `422` Unprocessable Entity báo lỗi các trường bắt buộc còn thiếu. | — |
| `TC-14` | Healthcheck API | `tests/api/test_status.py::test_status_health_endpoint_valid_metadata_returned` | Kiểm tra endpoint `GET /status` trả metadata hệ thống | 1. Gửi `GET /status`.<br>2. Kiểm tra mã HTTP và metadata phản hồi. | Không yêu cầu payload | HTTP `200`, đủ `version`, `app_name`, `environment`. | — |

### 5.2. BDD Checkout End-to-End (1 Scenario Outline / 2 lượt thực thi)

| Test ID | Chức năng | Pytest Node ID | Mô tả | Các bước thực hiện | Dữ liệu đầu vào | Kết quả mong đợi | Bug ID |
|---|---|---|---|---|---|---|---|
| `TC-15` | Đặt hàng E2E (Cash on Delivery) | `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[pliers-Cash on Delivery]` | Kịch bản Gherkin từ tìm kiếm `pliers` tới thanh toán COD hoàn chỉnh | 1. Mở trang chủ, tìm `"pliers"`.<br>2. Mở sản phẩm còn hàng và thêm vào giỏ.<br>3. Mở giỏ hàng kiểm tra số lượng, đơn giá, thành tiền.<br>4. Đăng nhập tài khoản cô lập, nhập địa chỉ thanh toán.<br>5. Chọn `Cash on Delivery` và xác nhận đặt hàng. | `user_factory()`, `checkout_data.json`, `keyword="pliers"`, `Cash on Delivery` | Thành tiền dòng bằng đơn giá; đặt hàng thành công hiển thị mã hóa đơn `INV-\d+` và giỏ hàng rỗng. | `BUG-003` |
| `TC-16` | Đặt hàng E2E (Bank Transfer) | `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[hammer-Bank Transfer]` | Kịch bản Gherkin từ tìm kiếm `hammer` tới thanh toán chuyển khoản | 1. Mở trang chủ, tìm `"hammer"`.<br>2. Mở sản phẩm còn hàng và thêm vào giỏ.<br>3. Kiểm tra giá trong giỏ hàng.<br>4. Đăng nhập, nhập địa chỉ billing.<br>5. Chọn `Bank Transfer`, điền thông tin ngân hàng và xác nhận. | `user_factory()`, `checkout_data.json`, `keyword="hammer"`, `Bank Transfer` | Thành tiền dòng bằng đơn giá; hiển thị mã hóa đơn `INV-\d+` và xóa sạch giỏ hàng. | `BUG-003` |

### 5.3. UI Testing & Network Interception (22 hàm test / 25 lượt thực thi)

| Test ID | Chức năng | Pytest Node ID | Mô tả | Các bước thực hiện | Dữ liệu đầu vào | Kết quả mong đợi | Bug ID |
|---|---|---|---|---|---|---|---|
| `TC-17` | Storage State UI | `tests/ui/test_account.py::test_account_saved_session_access_granted[chromium]` | Truy cập `/account` trực tiếp bằng phiên `storage_state` đã lưu | 1. Dùng `authenticated_page` nạp cookie/storage từ `StorageStateManager`.<br>2. Điều hướng `/account`. | `StorageStateManager` (`registered_user`) | Trang `My account` hiển thị ngay không bị đẩy về `/auth/login`. | — |
| `TC-18` | Hồ sơ tài khoản UI | `tests/ui/test_account.py::test_account_profile_displays_registered_user_details[chromium]` | Đối chiếu `email`, `first_name`, `last_name` trên UI `/account/profile` | 1. Dùng `authenticated_page` mở `/account` -> Profile.<br>2. Đọc giá trị các ô `email`, `first-name`, `last-name`. | Tài khoản phiên `registered_user` | Cả `email`, `first-name`, `last-name` hiển thị khớp với thông tin đã đăng ký. | `BUG-005` |
| `TC-19` | Đăng nhập UI | `tests/ui/test_auth.py::test_auth_login_valid_credentials_account_displayed[chromium]` | Đăng nhập giao diện thành công bằng tài khoản hợp lệ | 1. Tạo tài khoản cô lập qua `user_factory()`.<br>2. Mở `/auth/login`, nhập email & password, bấm Login. | `user_factory()` | Chuyển tới `/account`, hiển thị tiêu đề `My account` và menu tên người dùng. | — |
| `TC-20` | Đăng nhập UI (Email sai) | `tests/ui/test_auth.py::test_auth_login_invalid_credentials_error_displayed[chromium-nonexistent-email]` | Báo lỗi khi đăng nhập bằng email chưa đăng ký | 1. Mở `/auth/login`.<br>2. Nhập email không tồn tại và mật khẩu sai, bấm Login. | `build_invalid_login_payload()` | Giữ nguyên ở `/auth/login` và hiển thị thông báo `Invalid email or password`. | — |
| `TC-21` | Đăng nhập UI (Mật khẩu sai) | `tests/ui/test_auth.py::test_auth_login_invalid_credentials_error_displayed[chromium-wrong-password]` | Báo lỗi khi đúng email nhưng sai mật khẩu | 1. Tạo user thật qua `user_factory()`.<br>2. Mở `/auth/login`, nhập đúng email và mật khẩu sai ngẫu nhiên, bấm Login. | `user_factory()`, `generate_strong_password()` | Giữ ở `/auth/login` và hiển thị thông báo `Invalid email or password`. | — |
| `TC-22` | Đăng xuất UI | `tests/ui/test_auth.py::test_auth_logout_clears_session_and_redirects_to_login[chromium]` | Đăng xuất UI xóa phiên và ngăn truy cập lại `/account` | 1. Đăng nhập với `isolated_authenticated_page`.<br>2. Mở menu người dùng và chọn Sign out.<br>3. Thử truy cập lại `/account`. | `isolated_authenticated_page` | Chuyển về `/auth/login`, hiện nút `Sign in`; truy cập `/account` tiếp theo bị đẩy về login. | — |
| `TC-23` | Giỏ hàng — Thêm sản phẩm | `tests/ui/test_cart.py::test_cart_add_product_correct_item_displayed[chromium]` | Thêm 1 sản phẩm còn hàng và kiểm tra thông tin hiển thị trong giỏ | 1. Mở trang chi tiết SP còn hàng (`in_stock_product`).<br>2. Bấm `Add to cart` và mở `/checkout`.<br>3. Kiểm tra tên, số lượng, `product-price`, `line-price`, `cart-total`. | `in_stock_product` chọn động qua API | Hiển thị đúng tên, SL `1`, `line-price == product-price` và `cart-total == product-price`. | `BUG-003` |
| `TC-24` | Giỏ hàng — Đổi số lượng | `tests/ui/test_cart.py::test_cart_quantity_update_recalculates_line_and_total[chromium]` | Đổi số lượng từ `1` lên `2` trong giỏ và kiểm tra tính lại tiền | 1. Thêm SP còn hàng vào giỏ và mở `/checkout`.<br>2. Đổi ô số lượng thành `2` và nhấn `Tab`.<br>3. Kiểm tra `line-price` và `cart-total`. | `in_stock_product` (SL `1 -> 2`) | Cả `line-price` và `cart-total` tự động tính lại thành `2 * đơn giá`. | `BUG-003` |
| `TC-25` | Giỏ hàng — Xóa sản phẩm | `tests/ui/test_cart.py::test_cart_remove_product_clears_cart[chromium]` | Xóa sản phẩm khỏi giỏ và kiểm tra giỏ trống | 1. Thêm SP vào giỏ và mở `/checkout`.<br>2. Nhấn nút xóa `a.btn-danger`.<br>3. Kiểm tra danh sách SP, badge và thông báo trống. | `in_stock_product` | Số dòng sản phẩm = `0`, badge giỏ hàng biến mất (`0`), hiện thông báo giỏ trống. | `BUG-004` |
| `TC-26` | Liên hệ — Submit rỗng | `tests/ui/test_contact.py::test_contact_form_empty_submission_displays_required_errors[chromium]` | Nhấn `Send` khi chưa nhập dữ liệu trên `/contact` | 1. Mở `/contact`.<br>2. Nhấn nút `Send` khi form trống.<br>3. Kiểm tra cảnh báo validation. | Form rỗng | Hiển thị các lỗi bắt buộc (`Subject is required`, `Message is required`, ...), không báo gửi thành công. | — |
| `TC-27` | Liên hệ — Upload file 0 byte | `tests/ui/test_contact.py::test_contact_form_valid_submission_with_empty_attachment_succeeds[chromium]` | Gửi biểu mẫu liên hệ hợp lệ kèm tệp đính kèm rỗng | 1. Mở `/contact`, điền thông tin từ `contact_data.json` và chọn Subject.<br>2. Đính kèm `empty-attachment.txt` (`0` byte).<br>3. Nhấn `Send`. | `contact_data.json`, tệp tạm `empty-attachment.txt` (`0` byte) | Gửi form thành công và hiển thị `"Thanks for your message! We will contact you shortly."`. | `BUG-006` |
| `TC-28` | Danh mục trang chủ | `tests/ui/test_home.py::test_home_product_catalog_products_displayed[chromium]` | Tải danh sách sản phẩm hợp lệ trên trang chủ | 1. Mở trang chủ.<br>2. Chờ danh sách thẻ sản phẩm hiển thị.<br>3. Kiểm tra tên khác rỗng và giá `> 0`. | Trang chủ mặc định | Hiển thị các thẻ sản phẩm có tên và giá hợp lệ (`> 0`). | — |
| `TC-29` | Tìm kiếm — `pliers` | `tests/ui/test_home.py::test_search_valid_keyword_matching_products_displayed[chromium-pliers]` | Tìm kiếm sản phẩm với từ khóa `pliers` | 1. Mở trang chủ.<br>2. Nhập `"pliers"` vào ô tìm kiếm và gửi.<br>3. Chờ phản hồi API tìm kiếm `200` và kiểm tên sản phẩm. | `search_data.json` (`keyword="pliers"`) | Mọi sản phẩm trả về đều chứa `"pliers"` trong tên. | — |
| `TC-30` | Tìm kiếm — `hammer` | `tests/ui/test_home.py::test_search_valid_keyword_matching_products_displayed[chromium-hammer]` | Tìm kiếm sản phẩm với từ khóa `hammer` | 1. Mở trang chủ.<br>2. Nhập `"hammer"` và bấm Search.<br>3. Kiểm tra API `200` và kết quả hiển thị. | `search_data.json` (`keyword="hammer"`) | Mọi sản phẩm trả về đều chứa `"hammer"` trong tên. | — |
| `TC-31` | Tìm kiếm — Không có kết quả | `tests/ui/test_home.py::test_search_unknown_keyword_no_results_displayed[chromium]` | Tìm kiếm từ khóa không tồn tại trên catalog | 1. Mở trang chủ.<br>2. Tìm `"zzzznonexistenttool999"`. | `"zzzznonexistenttool999"` | Hiển thị trạng thái `0 products found` và 0 thẻ sản phẩm. | — |
| `TC-32` | Đặt lại tìm kiếm | `tests/ui/test_home.py::test_search_reset_restores_product_catalog[chromium]` | Bấm nút Reset sau khi tìm kiếm không thấy sản phẩm | 1. Tìm từ khóa không tồn tại để nhận 0 kết quả.<br>2. Nhấn nút `Reset`. | `"zzzznonexistenttool999"` | Ô tìm kiếm rỗng, ẩn caption tìm kiếm và số lượng sản phẩm khôi phục về ban đầu. | — |
| `TC-33` | Sắp xếp giá tăng dần | `tests/ui/test_home.py::test_sort_by_price_products_ordered_correctly[chromium-price-ascending]` | Sắp xếp sản phẩm theo `price,asc` | 1. Mở trang chủ.<br>2. Chọn `price,asc` trong dropdown Sort và chờ API trả kết quả.<br>3. Kiểm tra thứ tự tên/giá trên UI. | `sort="price,asc"` | Danh sách hiển thị khớp API và có đơn giá tăng dần. | — |
| `TC-34` | Sắp xếp giá giảm dần | `tests/ui/test_home.py::test_sort_by_price_products_ordered_correctly[chromium-price-descending]` | Sắp xếp sản phẩm theo `price,desc` | 1. Mở trang chủ.<br>2. Chọn `price,desc` trong dropdown Sort.<br>3. Kiểm tra thứ tự tên/giá trên UI. | `sort="price,desc"` | Danh sách hiển thị khớp API và có đơn giá giảm dần. | — |
| `TC-35` | Price Slider (Bộ lọc giá) | `tests/ui/test_home.py::test_price_slider_reduce_maximum_products_within_range[chromium]` | Kéo/giảm giá tối đa trên `ngx-slider-max` và kiểm tra kết quả lọc | 1. Mở trang chủ, đọc giá trị `aria-valuenow` ban đầu của slider max.<br>2. Nhấn phím `PageDown` để giảm trần giá.<br>3. Kiểm tra giá mọi sản phẩm hiển thị. | Thanh trượt `ngx-slider` max | Giá trị `aria-valuenow` giảm và mọi giá sản phẩm hiển thị nằm trong khoảng `[min, max_sau]`. | — |
| `TC-36` | Footer — Mở tab mới | `tests/ui/test_home.py::test_footer_github_link_opens_new_tab_with_toolshop_repo[chromium]` | Click liên kết GitHub ở footer mở tab trình duyệt mới | 1. Mở trang chủ (1 tab).<br>2. Click link GitHub ở footer trong `expect_popup()`.<br>3. Kiểm tra URL tab mới rồi đóng tab mới sạch sẽ. | Liên kết GitHub ở footer | Mở đúng tab mới trỏ tới repo Practice Software Testing, đóng tab mới không ảnh hưởng trang chính. | — |
| `TC-37` | Network Mock — Chặn ảnh | `tests/ui/test_network.py::test_network_block_images_catalog_remains_functional[chromium]` | Chặn mọi request `resource_type == "image"` qua `page.route()` | 1. Gắn handler `page.route('**/*', ...)` hủy request `image`.<br>2. Mở trang chủ, xem sản phẩm và mở chi tiết.<br>3. Dọn route qua `page.unroute`. | `page.route('**/*')` | Có request ảnh bị abort nhưng danh sách sản phẩm và trang chi tiết vẫn hoạt động bình thường. | — |
| `TC-38` | Network Mock — Catalog rỗng | `tests/ui/test_network.py::test_network_mock_empty_catalog_no_products_displayed[chromium]` | Giả lập API `/products` trả về danh sách rỗng bằng `page.route()` | 1. Chặn request API catalog và fulfill HTTP `200` với `{"data": [], "total": 0}`.<br>2. Mở trang chủ.<br>3. Kiểm tra UI trạng thái rỗng và unroute. | Payload mock JSON `{"data": [], "total": 0}` | Hết skeleton/loading, hiển thị 0 thẻ sản phẩm nhưng các điều khiển search/sort vẫn hiển thị. | — |
| `TC-39` | Chi tiết sản phẩm | `tests/ui/test_product.py::test_product_detail_selected_product_information_matches[chromium]` | Mở chi tiết sản phẩm từ trang chủ và đối chiếu thông tin | 1. Lấy tên/giá SP đầu trên trang chủ.<br>2. Click mở trang chi tiết `/product/{id}`.<br>3. Đối chiếu tên, giá, mô tả và số lượng mặc định. | Sản phẩm đầu trang chủ | Tên, giá khớp trang chủ; mô tả khác rỗng và ô số lượng mặc định là `'1'`. | — |
| `TC-40` | Chi tiết sản phẩm — Tăng/Giảm SL | `tests/ui/test_product.py::test_product_quantity_increase_decrease_value_updated[chromium]` | Thử nút `+` (`increase-quantity`) và `-` (`decrease-quantity`) | 1. Mở chi tiết SP còn hàng (`stock >= 3`).<br>2. Nhấn `+` (`1 -> 2 -> 3`) rồi nhấn `-` (`3 -> 2 -> 1`). | `in_stock_product` (`stock >= 3`) | Số lượng tăng từ `1 -> 2 -> 3` khi bấm `+`, giảm về `1` khi bấm `-` và không nhỏ hơn `1`. | `BUG-002` |
| `TC-41` | Chi tiết sản phẩm — Hết hàng | `tests/ui/test_product.py::test_product_out_of_stock_purchase_controls_disabled[chromium]` | Kiểm tra sản phẩm hết hàng vô hiệu hóa các nút mua | 1. Tìm sản phẩm hết hàng động qua API (`out_of_stock_product`).<br>2. Mở `/product/{id}`.<br>3. Kiểm tra nhãn `Out of stock` và trạng thái disabled của nút mua/tăng giảm SL. | `out_of_stock_product` | Hiển thị `"Out of stock"` và vô hiệu hóa nút `Add to cart` cùng các nút điều chỉnh số lượng. | — |

---

## 6. Hạ tầng CI/CD (GitHub Actions & Docker)

Workflow [`.github/workflows/ci.yml`](.github/workflows/ci.yml) thực hiện kiểm thử tự động trên Ubuntu runner (`ubuntu-latest`, giới hạn 25 phút/job):

- **Triggers:**
  - `push` vào nhánh `main`.
  - `pull_request` vào nhánh `main`.
  - `workflow_dispatch` với input tùy chọn `buggy_target`: **`public`** *(mặc định)* hoặc **`docker`** *(fallback cô lập)*.
- **Phân quyền & Concurrency:** `permissions: contents: read`; tự động hủy run cũ (`cancel-in-progress: true`) chỉ với `pull_request` (giữ `false` trên `push` và `workflow_dispatch` của `main`).
- **Job 1 — `prod-cross-browser` (bắt buộc PASS, không `continue-on-error`):**
  1. Khởi chạy bộ container Toolshop Docker `sprint5:2.5` + `nginx:1.27.5-alpine` ([`toolshop/docker-compose.yml`](toolshop/docker-compose.yml), [`toolshop/nginx/default.conf`](toolshop/nginx/default.conf)) bằng `docker compose ... up -d --wait` với healthcheck ở cả 4 service (`mariadb`, `laravel-api`, `web`, `angular-ui`).
  2. Chạy ma trận song song 3 trình duyệt: **`chromium`**, **`firefox`**, **`webkit`** (`fail-fast: false`).
  3. Cài Python `3.12`, dependencies (`requirements.txt`), cache binary Playwright và cài OS dependencies.
  4. Kiểm tra container & `nginx -t`, chạy migration & seed database Laravel (`php artisan migrate:fresh --seed --force`), sau đó chờ sẵn sàng qua [`utils/wait_for_app.py`](utils/wait_for_app.py).
  5. Chạy toàn bộ 41 test với `-n 2 --reruns 1 --self-contained-html`, xuất `report.html`, `pytest.log`, `readiness.log`.
  6. Nếu có lỗi, phân loại nguyên nhân bằng [`utils/ci_diagnostics.py`](utils/ci_diagnostics.py) và gom log container.
  7. Luôn chạy [`utils/sanitize_artifacts.py`](utils/sanitize_artifacts.py) với cờ `--strict` trước khi upload `actions/upload-artifact@v4` (`retention-days: 7`) — từ chối upload nếu phát hiện secret/ZIP lỗi — và luôn teardown Docker (`down -v --remove-orphans`).
- **Job 2 — `buggy-regression` (`chromium`, `continue-on-error: true`, KHÔNG bật `--reruns`):**
  - Mặc định `BUGGY_TARGET=public`: kiểm tra readiness tối đa `60s` tới `https://with-bugs.practicesoftwaretesting.com` / `https://api-with-bugs.practicesoftwaretesting.com`, chạy **tuần tự 1 worker** (giảm tải lên host công khai).
  - Tùy chọn `BUGGY_TARGET=docker` qua `workflow_dispatch`: khởi chạy Toolshop `sprint5-with-bugs:2.5`, seed database, chạy `-n 2`.
  - Chạy `utils.ci_diagnostics` để phân biệt rõ giữa `INFRASTRUCTURE FAILURE` (`BUGGY PUBLIC CI BLOCKED BY INFRASTRUCTURE`), `EXPECTED PRODUCT DEFECT` (`30 passed, 11 failed` khớp `BUG-001`..`BUG-007`), `UNEXPECTED TEST FAILURE` và `SUCCESS`, sau đó sanitize `--strict` và upload artifact.

### Minh chứng GitHub Actions & Pull Requests thực tế

- **Pull Requests đã merge trên GitHub ([PR #1](https://github.com/huyhoang2k5/toolshop-automation/pull/1), [PR #2](https://github.com/huyhoang2k5/toolshop-automation/pull/2), [PR #3](https://github.com/huyhoang2k5/toolshop-automation/pull/3), [PR #4](https://github.com/huyhoang2k5/toolshop-automation/pull/4) — `mmhung`, [PR #5](https://github.com/huyhoang2k5/toolshop-automation/pull/5) — `doanvietan`):**
  ![Danh sách PR đã merge](docs/screenshots/github/prs-merged-list.png)
  ![PR #1 đã merge vào main](docs/screenshots/github/pr1-merged.png)
  ![PR #2 đã merge vào main](docs/screenshots/github/pr2-merged.png)
- **GitHub Actions Run #8 (`workflow_dispatch` `buggy_target=docker` đạt `Success`) & danh sách 4 artifacts đã upload:**
  ![Tổng quan GitHub Actions Run #8 Success](docs/screenshots/ci/run8-docker-overview.png)
  ![Danh sách 4 Artifacts được tạo và kiểm duyệt trong Run #8](docs/screenshots/ci/run8-artifacts-list.png)
- **Các job riêng lẻ trong Run #8 (`PROD chromium`, `PROD firefox`, `PROD webkit`, `BUGGY Regression`):**
  - Job trên GitHub UI: [Run #8 PROD Chromium](docs/screenshots/ci/run8-prod-chromium.png) | [Run #8 PROD Firefox](docs/screenshots/ci/run8-prod-firefox.png) | [Run #8 PROD WebKit](docs/screenshots/ci/run8-prod-webkit.png) | [Run #8 BUGGY Docker Job](docs/screenshots/ci/run8-buggy-docker-job.png)
  - Ảnh chụp `report.html` sạch được sinh từ CI Run #8:
    - ![Báo cáo HTML PROD Chromium Run #8 (41 Passed)](docs/screenshots/ci/run8-prod-chromium-report.png)
    - ![Báo cáo HTML PROD Firefox Run #8 (41 Passed)](docs/screenshots/ci/run8-prod-firefox-report.png)
    - ![Báo cáo HTML PROD WebKit Run #8 (41 Passed)](docs/screenshots/ci/run8-prod-webkit-report.png)
    - ![Báo cáo HTML BUGGY Docker Run #8 (11 Failed, 30 Passed)](docs/screenshots/ci/run8-buggy-docker-report.png)
- **Minh chứng Playwright Trace Viewer từ bản trace đã sanitize của Run #8 (`BUG-003` — Line total `$00.00`):**
  ![Playwright Trace Viewer kiểm tra lỗi BUG-003 từ Run #8](docs/screenshots/ci/trace-viewer-bug003-docker.png)
- **Minh chứng Cloudflare Turnstile trên GitHub Actions Run #7 (`BUGGY_TARGET=public`):**
  ![Cloudflare Security Verification trên BUGGY Public Run #7](docs/screenshots/ci/run7-cloudflare-turnstile.png)
  ![Tổng quan Annotation và Artifact Run #7](docs/screenshots/ci/run7-public-cloudflare-summary.png)

---

## 7. Kết quả kiểm thử tổng hợp (Local & GitHub Actions)

| Đợt chạy | Môi trường & Trình duyệt | Kết quả thực tế | Thời gian | Phân loại / Nhận xét |
|---|---|---|---|---|
| **Stage 9B.5 Local PROD Public** | Public PROD, Chromium (`-n 2`) | **41 passed, 0 failed** | `87.33s` | `SUCCESS` — 100% pass trên máy cục bộ |
| **Stage 9B.5 Local BUGGY Public (Run 2)** | Public BUGGY, Chromium (tuần tự) | **30 passed, 11 failed** | `155.94s` | `EXPECTED PRODUCT DEFECT` — tái hiện đủ **7 bug độc lập** |
| **Stage 9B.5 Local BUGGY Public (Run 1)** | Public BUGGY, Chromium (tuần tự) | `28 passed, 13 failed` | `286.62s` | `INFRASTRUCTURE FAILURE` — gặp sự cố mạng `HTTP 522` Cloudflare origin timeout |
| **[GitHub Actions Run #5](https://github.com/huyhoang2k5/toolshop-automation/actions/runs/47269647572)** (`main` @ `78c51dd`) | PROD Docker Chromium / Firefox / WebKit; BUGGY Docker | **PROD Chromium: 41 passed**<br>**PROD Firefox: 41 passed**<br>**PROD WebKit: 41 passed**<br>**BUGGY Docker: 30 passed, 11 failed** | `34.08s` / `38.70s` / `39.83s` / `46.27s` | Overall **`success`** — xác nhận đầy đủ 3 trình duyệt PROD và 7 bug trên Docker |
| **[GitHub Actions Run #7](https://github.com/huyhoang2k5/toolshop-automation/actions/runs/47274262148)** (`main` @ `fa388fe`, `BUGGY_TARGET=public`) | PROD Docker Chromium / Firefox / WebKit; BUGGY Public | **PROD Chromium: 41 passed**<br>**PROD Firefox: 41 passed**<br>**PROD WebKit: `cancelled`** *(apt mirror timeout 25m)*<br>**BUGGY Public: 11 passed, 27 failed, 3 errors** | `29.89s` / `34.89s` / `25m+` / `339.99s` | **11 API passed** + **3 API failed (`BUG-001`, `BUG-007`)**; **24 UI/BDD failed + 3 setup error** do **Cloudflare Turnstile** (`INFRASTRUCTURE FAILURE`). Không tính 27 lượt UI/BDD bị chặn là bug sản phẩm. |
| **[GitHub Actions Run #8](https://github.com/huyhoang2k5/toolshop-automation/actions/runs/47276354497)** (`main` @ `fa388fe`, `workflow_dispatch` `buggy_target=docker`) | PROD Docker Chromium / Firefox / WebKit; BUGGY Docker Fallback | **PROD Chromium: 41 passed**<br>**PROD Firefox: 41 passed**<br>**PROD WebKit: 41 passed**<br>**BUGGY Docker: 30 passed, 11 failed** | `35.69s` / `46.48s` / `56.20s` / `46.87s` | Overall **`success`** — `BUGGY Docker` tái hiện đúng 7 bug (`EXPECTED PRODUCT DEFECT`); không đánh đồng Docker fallback với BUGGY public trên GitHub runner |

---

## 8. Giới hạn kỹ thuật

1. **Cloudflare Turnstile trên GitHub-hosted runner:** Khi chạy job `buggy-regression` ở chế độ mặc định `BUGGY_TARGET=public` từ dải IP công cộng của Azure/GitHub Actions, `with-bugs.practicesoftwaretesting.com` có thể trả về thử thách bảo mật *"Verify you are human"* (`HTTP 403`, `cf-mitigated=challenge`) khiến toàn bộ 27 lượt UI/BDD bị chặn, trong khi 14 lượt API trên `api-with-bugs.practicesoftwaretesting.com` vẫn thực thi bình thường.
2. **Sự cố mạng / `HTTP 522` trên website public:** Website công khai đôi lúc phản hồi `HTTP 522` (origin timeout từ Cloudflare như từng ghi nhận ở Run 1 cục bộ Stage 9B.5) hoặc chậm bất thường.
3. **Phân tách lỗi hạ tầng và lỗi sản phẩm:** Mọi lỗi DNS, TLS, timeout mạng, `HTTP 522` hay Cloudflare Turnstile đều được `utils.ci_diagnostics` phân loại là `INFRASTRUCTURE FAILURE` — **không tính là lỗi nghiệp vụ của ứng dụng Toolshop**.
4. **Docker Fallback (`workflow_dispatch` `buggy_target=docker`):** Bộ container `sprint5-with-bugs:2.5` đóng vai trò môi trường tái lập ổn định cho CI khi server công khai chặn bot từ runner IP. Ngoài ra, một số job đơn lẻ trên Ubuntu runner (như `PROD (webkit)` ở Run #7) có thể chạm ngưỡng `timeout-minutes: 25` nếu mirror `azure.archive.ubuntu.com` tải gói OS chậm tạm thời.
5. **Thời hạn lưu trữ artifact:** Artifact upload trên GitHub Actions có `retention-days: 7` theo cấu hình workflow.
6. **Nguyên tắc an toàn:** Dự án tuyệt đối **không** giải/vượt Cloudflare CAPTCHA/Turnstile, **không** giả mạo danh tính trình duyệt và **không** tắt xác minh TLS trong bất kỳ kịch bản nào.

---

## 9. Bảng đối chiếu tiêu chí đề bài

Đánh giá trung thực theo bằng chứng thực tế trong repository và GitHub tính đến sau khi hoàn tất PR #5 (chuẩn bị PR #6):

| Hạng mục đề bài | Trạng thái | Bằng chứng đối chiếu trực tiếp |
|---|---|---|
| POM và locator priority | **PASS** | `pages/*.py` tách riêng khỏi test; ưu tiên `get_by_test_id` (9–22 call/trang) và `get_by_role`, chỉ dùng CSS tối thiểu cho `ngx-slider` / `btn-danger`. |
| Tối thiểu 12 UI test | **PASS** | `20` hàm / `23` lượt UI thông thường (cộng thêm `2` Network Mock và `2` BDD E2E). |
| Đủ 6 nhóm chức năng UI | **PASS** | Catalog/Search/Sort/Slider/Footer (`test_home.py`), Product Detail (`test_product.py`), Auth/Logout (`test_auth.py`), Account/Profile (`test_account.py`), Cart (`test_cart.py`), Contact (`test_contact.py`). |
| Price slider | **PASS** | `TC-35` (`test_price_slider_reduce_maximum_products_within_range`) thao tác `ngx-slider-max` bằng `PageDown` và kiểm khoảng giá sản phẩm. |
| Contact file upload | **PASS** | `TC-27` (`test_contact_form_valid_submission_with_empty_attachment_succeeds`) đính kèm tệp `0` byte `empty-attachment.txt`. |
| New tab GitHub footer | **PASS** | `TC-36` (`test_footer_github_link_opens_new_tab_with_toolshop_repo`) dùng `expect_popup()` kiểm URL repo và đóng tab sạch. |
| Parametrize | **PASS** | `@pytest.mark.parametrize` ở `test_home.py`, `test_auth.py`, `tests/api/test_auth.py` và `Examples` trong `checkout.feature`. |
| JSON/CSV data-driven | **PASS** | `data/search_data.json`, `data/contact_data.json`, `data/checkout_data.json`; `utils/data_loader.py` hỗ trợ cả `load_json_data` và `load_csv_data` *(suite hiện dùng JSON)*. |
| Session/function fixtures | **PASS** | `conftest.py`: session (`app_config`, `registered_user`, `token_session`, `storage_state_manager`) và function (`api_context`, `authenticated_api`, `authenticated_page`, `user_factory`, `isolated_authenticated_page`). |
| Storage state | **PASS** | `StorageStateManager` (`utils/auth.py`) + `authenticated_page` nạp `storage_state.json` và `sessionStorage` (`TC-17`, `TC-18`). |
| Pytest markers | **PASS** | `pytest.ini` đăng ký `--strict-markers` với `smoke`, `regression`, `api`, `ui`, `bdd`, `mock`. |
| APIRequestContext | **PASS** | `playwright.request.new_context` trong `conftest.py` và `utils/auth.py`. |
| HTTP methods | **PASS** | Đề bài yêu cầu tối thiểu 2 HTTP methods; dự án đã triển khai và kiểm thử `GET`, `POST`, `PUT` trong `tests/api/*.py`. |
| Negative API test | **PASS** | `TC-02` (`401`), `TC-04`/`TC-05` (`401`), `TC-10` (`404`), `TC-12` (`409` trùng email), `TC-13` (`422` thiếu trường). |
| JSON structure/type | **PASS** | `TC-08`, `TC-09`, `TC-11`, `TC-14` kiểm tra schema JSON và kiểu dữ liệu trường trả về. |
| Token authentication | **PASS** | `TokenSession`, `Bearer` header, kiểm tra token hợp lệ (`TC-03`), từ chối sai/thiếu token (`TC-04`, `TC-05`) và thu hồi sau logout (`TC-06`). |
| Resource blocking | **PASS** | `TC-37` (`test_network_block_images_catalog_remains_functional`) dùng `page.route` chặn ảnh. |
| Mock response | **PASS** | `TC-38` (`test_network_mock_empty_catalog_no_products_displayed`) mock HTTP `200` catalog rỗng `{"data": [], "total": 0}`. |
| BDD Scenario Outline và Examples | **PASS** | `tests/bdd/features/checkout.feature` (`pliers` + `Cash on Delivery`, `hammer` + `Bank Transfer`) gắn với `test_checkout_steps.py`. |
| Public repository | **PASS** | <https://github.com/huyhoang2k5/toolshop-automation> truy cập công khai. |
| Branch protection | **PASS** | Đã xác minh cấu hình thực tế qua GitHub API: `enforce_admins: true`, required checks `PROD (chromium|firefox|webkit)`, `strict: true`, `allow_force_pushes: false`, `allow_deletions: false`. |
| Tối thiểu 3 PR đã merge | **PASS** | Đã merge **5 PR** vào `main` ([PR #1](https://github.com/huyhoang2k5/toolshop-automation/pull/1), [PR #2](https://github.com/huyhoang2k5/toolshop-automation/pull/2), [PR #3](https://github.com/huyhoang2k5/toolshop-automation/pull/3) bởi `huyhoang2k5`; [PR #4](https://github.com/huyhoang2k5/toolshop-automation/pull/4) bởi `mmhung`; [PR #5](https://github.com/huyhoang2k5/toolshop-automation/pull/5) bởi `doanvietan`), đầy đủ mô tả và kết quả CI. |
| Đóng góp thật của thành viên | **PASS** | Lịch sử commit/PR thực tế trên nhánh `main` và tab Contributors của GitHub ghi nhận đủ cả **3 thành viên**: `huyhoang2k5`, `mmhung` (`Le Minh Hung`) và `doanvietan` (`Đoàn Việt Ân`). |
| CI matrix | **PASS** | Run #5, Run #6, Run #8 hoàn thành thành công toàn bộ matrix `chromium`, `firefox`, `webkit` (`41/41`). |
| HTML report | **PASS** | Sinh báo cáo `pytest-html` `--self-contained-html` ở cục bộ và trong 4 artifact của mỗi CI run (`report.html`). |
| Trace | **PASS** | `pytest.ini` bật `--tracing=retain-on-failure`; đã trích xuất và mở thành công Trace Viewer trên bản trace đã sanitize (`trace-viewer-bug003-docker.png`). |
| Screenshot | **PASS** | `pytest.ini` bật `--screenshot=only-on-failure`; ảnh `BUG-001`..`BUG-007` và ảnh CI/GitHub lưu trong `docs/screenshots/`. |
| Rerun | **PASS** | Bật `--reruns 1` cho `prod-cross-browser` trên CI và tắt hẳn `--reruns` ở `buggy-regression` để không che giấu lỗi nghiệp vụ. |
| Parallel execution | **PASS** | Chạy ổn định `-n 2` (`pytest-xdist`) trên PROD (`87.33s` public local; `26s–56s` trên CI) và BUGGY Docker (`46.87s`). |
| PROD/BUGGY cùng suite | **PASS** | Dùng cùng 41 test, chuyển đổi hoàn toàn qua `--env=prod` / `--env=buggy` hoặc biến môi trường CI. |
| `BUG_REPORT.md` | **PASS** | Tài liệu [`docs/BUG_REPORT.md`](docs/BUG_REPORT.md) mô tả đủ 7 lỗi độc lập kèm bằng chứng, tách riêng lỗi Cloudflare hạ tầng. |
| `README.md` | **PASS** | Tài liệu đầy đủ kiến trúc, cài đặt, lệnh chạy, 41 test case, CI/CD, kết quả thực nghiệm, giới hạn kỹ thuật và bảng đối chiếu. |
| AI disclosure | **PASS** | Mục 11 khai báo rõ ràng phạm vi sử dụng ChatGPT và Antigravity. |

---

## 10. Báo cáo lỗi & Bảo mật

### 10.1. Tóm tắt 7 lỗi nghiệp vụ độc lập
Chi tiết đầy đủ nằm tại **[docs/BUG_REPORT.md](docs/BUG_REPORT.md)**:
1. **`BUG-001` (Critical):** API trả trường `password` trong phản hồi JSON của `/users/register` (`TC-11`) và `/users/me` (`TC-03`).
2. **`BUG-002` (Medium):** Nút tăng số lượng (`+`) trên trang chi tiết sản phẩm không hoạt động (`TC-40`).
3. **`BUG-003` (High):** Cột thành tiền từng dòng (`line-price`) trong giỏ hàng luôn hiển thị `$00.00` (`TC-23`, `TC-24`, `TC-15`, `TC-16`).
4. **`BUG-004` (High):** Nút xóa dòng sản phẩm trong giỏ hàng không xóa được sản phẩm (`TC-25`).
5. **`BUG-005` (High):** Trang Profile hiển thị sai First Name – hoán đổi với Last Name (`TC-18`).
6. **`BUG-006` (High):** Form Contact báo `"Subject is required"` dù đã chọn Subject hợp lệ và gửi kèm tệp 0 byte (`TC-27`).
7. **`BUG-007` (High):** API `PUT /users/{id}` trả `200 {"success": true}` nhưng không lưu `first_name` mới khi kiểm tra lại qua `GET /users/me` (`TC-07`).

### 10.2. Cơ chế bảo mật trong repository
- [`utils/security.py`](utils/security.py): `SecretStr` và `RedactedDict` che giấu mật khẩu ngẫu nhiên và JWT token trong log/traceback Pytest.
- [`utils/sanitize_artifacts.py`](utils/sanitize_artifacts.py): quét và làm sạch toàn bộ file HTML, `.log`, `.txt` và lưu trữ lại bên trong mọi `trace*.zip` với chế độ `--strict` trước khi upload CI artifact.
- Toàn bộ tệp nhạy cảm (`.env`, `.auth/`, `reports/`, `*.zip`) đều được loại trừ trong [`.gitignore`](.gitignore).

---

## 11. Khai báo sử dụng AI

Trong quá trình thực hiện đồ án, dự án có sử dụng công cụ AI hỗ trợ (**ChatGPT** và **Antigravity**) một cách minh bạch trong các phạm vi sau:
1. Phân tích yêu cầu đề bài và rà soát tiêu chí kỹ thuật/học thuật.
2. Hỗ trợ lập kế hoạch từng giai đoạn phát triển và kiến trúc POM/fixture/CI.
3. Hỗ trợ triển khai mã nguồn kiểm thử, cơ chế `StorageStateManager`, `sanitize_artifacts` và chẩn đoán CI.
4. Hỗ trợ phân tích nguyên nhân lỗi thực nghiệm (như sự cố multi-arch Docker image và phân loại Cloudflare Turnstile vs lỗi sản phẩm).
5. Hỗ trợ rà soát chất lượng code, quét bảo mật và kiểm tra chéo với pytest collection.
6. Hỗ trợ biên soạn và trình bày tài liệu ([`README.md`](README.md), [`docs/BUG_REPORT.md`](docs/BUG_REPORT.md)) dựa trên số liệu thực tế đã chạy kiểm chứng.

> **Cam kết trung thực:** Không tự tuyên bố các thành viên trong nhóm đã tự viết toàn bộ code hay tự kiểm chứng mọi nội dung nếu chưa có đóng góp/xác nhận thực tế trong lịch sử Git và bảng phân công thành viên ở mục 2.
