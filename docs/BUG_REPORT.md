# BÁO CÁO LỖI TOOLSHOP AUTOMATION TESTING

Báo cáo tổng hợp **7 lỗi nghiệp vụ độc lập** được phát hiện khi chạy cùng một bộ kiểm thử tự động (41 lượt thực thi) trên hai môi trường:
- **PROD (`practicesoftwaretesting.com` & Docker `sprint5:2.5`):**
  - Cục bộ PROD Public Chromium (Stage 9B.5): **41/41 PASS**.
  - GitHub Actions Run #5 & Run #8 (Docker `sprint5:2.5` trên Chromium, Firefox, WebKit): **41/41 PASS trên cả 3 trình duyệt**.
- **BUGGY (`with-bugs.practicesoftwaretesting.com` & Docker `sprint5-with-bugs:2.5`):**
  - Cục bộ BUGGY Public Chromium (Stage 9B.5 Run 2): **30 PASSED, 11 FAILED, 0 ERROR** (tái hiện đủ **7/7 lỗi độc lập**).
  - GitHub Actions Run #5 & Run #8 (`buggy_target=docker`, Chromium): **30 PASSED, 11 FAILED, 0 ERROR** (phân loại `EXPECTED PRODUCT DEFECT` cho **7/7 lỗi độc lập**).
  - GitHub Actions Run #6 & Run #7 (`BUGGY_TARGET=public` mặc định): 14 API test thực thi đầy đủ (`11 PASSED`, `3 FAILED` tái hiện `BUG-001` và `BUG-007`), còn 27 lượt UI/BDD (`24 FAILED`, `3 setup ERROR`) bị Cloudflare Turnstile chặn trên runner IP và được phân loại thành `INFRASTRUCTURE FAILURE` (không tính là lỗi sản phẩm).

---

## 1. Bảng tổng hợp 7 lỗi nghiệp vụ độc lập

| Bug ID | Tiêu đề | Chức năng | Mức độ (Severity) | Test ID | Kết quả PROD | Kết quả BUGGY | Trạng thái |
|---|---|---|---|---|---|---|---|
| `BUG-001` | API làm lộ trường `password` trong phản hồi JSON | Đăng ký / Hồ sơ API | **Nghiêm trọng (Critical)** | `TC-11`, `TC-03` | PASS | FAIL | Đã xác minh |
| `BUG-002` | Nút tăng số lượng (`+`) không hoạt động | Chi tiết sản phẩm | **Trung bình (Medium)** | `TC-40` | PASS | FAIL | Đã xác minh |
| `BUG-003` | Line total trong giỏ hàng luôn hiển thị `$00.00` | Giỏ hàng / Checkout | **Cao (High)** | `TC-23`, `TC-24`, `TC-15`, `TC-16` | PASS | FAIL | Đã xác minh |
| `BUG-004` | Không thể xóa sản phẩm khỏi giỏ hàng | Giỏ hàng | **Cao (High)** | `TC-25` | PASS | FAIL | Đã xác minh |
| `BUG-005` | Trang Profile hiển thị sai First Name (hoán đổi với Last Name) | Tài khoản / Hồ sơ UI | **Cao (High)** | `TC-18` | PASS | FAIL | Đã xác minh |
| `BUG-006` | Form Contact không nhận Subject đã chọn | Liên hệ (Contact) | **Cao (High)** | `TC-27` | PASS | FAIL | Đã xác minh |
| `BUG-007` | API cập nhật profile không lưu giá trị `first_name` mới | Hồ sơ khách hàng API | **Cao (High)** | `TC-07` | PASS | FAIL | Đã xác minh |

---

## 2. Chi tiết từng lỗi nghiệp vụ

### BUG-001 – API làm lộ trường `password` trong phản hồi JSON

- **Bug ID:** `BUG-001`
- **Tiêu đề:** API trả về trường `password` trong phản hồi JSON khi đăng ký và truy xuất hồ sơ người dùng.
- **Chức năng:** Đăng ký tài khoản và truy xuất thông tin người dùng qua API (`/users/register`, `/users/me`).
- **Môi trường:** `BUGGY` (`https://with-bugs.practicesoftwaretesting.com` / `https://api-with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`).
- **Điều kiện tiên quyết:** API Toolshop BUGGY hoạt động bình thường; dữ liệu tạo tài khoản khách hàng mới duy nhất theo phiên chạy (`user_factory` / `build_user_payload('buggy')`).
- **Các bước tái hiện:**
  1. Gửi `POST /users/register` với payload khách hàng mới hợp lệ (`first_name`, `last_name`, `email` duy nhất, `password` ngẫu nhiên 16 ký tự, `dob`, `phone`, địa chỉ phẳng cho BUGGY).
  2. Kiểm tra mã HTTP phản hồi (`201`) và cấu trúc JSON trả về.
  3. Đăng nhập lấy token (`POST /users/login`) và gọi tiếp `GET /users/me` với header `Authorization: Bearer <token>`.
  4. Kiểm tra sự xuất hiện của khóa nhạy cảm (`password`, `password_hash`) trong JSON phản hồi.
- **Dữ liệu kiểm thử:** Tài khoản sinh tự động `toolshop-<uuid>@example.com`, `first_name="Automation"`, `last_name="Tester"`, mật khẩu ngẫu nhiên sinh bởi `generate_strong_password()` (đã ẩn trong log và báo cáo).
- **Expected result:** Đăng ký và truy xuất hồ sơ thành công (`201` / `200`) nhưng phản hồi JSON không được chứa trường `password` hoặc `password_hash`.
- **Actual result:** Cả `POST /users/register` lẫn `GET /users/me` trên BUGGY đều trả về khóa `password` chứa chuỗi dạng hash; giá trị thực đã được che bằng `RedactedDict`.
- **Test ID:** `TC-11` (chính), `TC-03` (cùng biểu hiện trên `/users/me`).
- **Pytest node ID:**
  - `tests/api/test_registration.py::test_registration_valid_data_account_created`
  - `tests/api/test_auth.py::test_profile_valid_token_user_details_returned`
- **Kết quả PROD:** PASS (tất cả lượt chạy, Stage 8: 0 lỗi).
- **Kết quả BUGGY:** FAIL (cả 2 test case đều thất bại ổn định ở Stage 8).
- **Screenshot hoặc trace:**
  - Bằng chứng công khai: ![Bằng chứng BUG-001](screenshots/BUG-001/api-registration-failed.png)
  - Chi tiết JSON đã làm sạch: lưu tham khảo cục bộ tại `reports/evidence/stage3-buggy/sanitized-api-evidence.json` (gitignored); raw trace lưu cục bộ tại `reports/validation/stage8/buggy-chromium/artifacts/tests-api-test-registration-py-test-registration-valid-data-account-created/trace.zip` (không đưa lên Git vì chứa dữ liệu nhạy cảm thô).
- **Severity và lý do phân loại:** **Nghiêm trọng (Critical)** – Vi phạm bảo mật nghiêm trọng (lộ thông tin định danh/hash mật khẩu qua API phản hồi), làm gia tăng rủi ro bẻ khóa offline hoặc lộ thông tin tài khoản.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện 100% qua mọi đợt chạy BUGGY cục bộ đến Stage 8, BUGGY Public cục bộ (Stage 9B.5), BUGGY Docker CI (Run #5, Run #8) và cả lớp API trên BUGGY Public CI (Run #6, Run #7).

---

### BUG-002 – Nút tăng số lượng (`+`) trên trang chi tiết sản phẩm không hoạt động

- **Bug ID:** `BUG-002`
- **Tiêu đề:** Nhấn nút tăng số lượng (`+`) trên trang chi tiết sản phẩm không làm tăng giá trị số lượng.
- **Chức năng:** Trang chi tiết sản phẩm (`/product/{id}`).
- **Môi trường:** `BUGGY` (`https://with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`).
- **Điều kiện tiên quyết:** Hệ thống có ít nhất một sản phẩm không phải đồ thuê còn hàng (`stock >= 3`), được chọn động qua API `/products` (ví dụ `Combination Pliers`).
- **Các bước tái hiện:**
  1. Mở trang chi tiết sản phẩm còn hàng trên môi trường BUGGY.
  2. Kiểm tra ô số lượng mặc định hiển thị giá trị `'1'`.
  3. Kiểm tra nút tăng (`[data-test="increase-quantity"]`) đang được kích hoạt.
  4. Nhấn nút tăng số lượng (`+`) và quan sát giá trị ô nhập liệu trong thời gian chờ 5 giây.
- **Dữ liệu kiểm thử:** Sản phẩm còn hàng được chọn động từ catalog (lần chạy Stage 8: `Combination Pliers`, `id=1`, `stock=11`).
- **Expected result:** Sau khi nhấn nút `+` một lần, giá trị ô số lượng cập nhật từ `'1'` lên `'2'`.
- **Actual result:** Giá trị ô `[data-test="quantity"]` vẫn giữ nguyên là `'1'` (không thay đổi sau toàn bộ thời gian chờ assertion).
- **Test ID:** `TC-40`.
- **Pytest node ID:** `tests/ui/test_product.py::test_product_quantity_increase_decrease_value_updated[chromium]`
- **Kết quả PROD:** PASS.
- **Kết quả BUGGY:** FAIL.
- **Screenshot hoặc trace:**
  - Bằng chứng công khai: ![Bằng chứng BUG-002](screenshots/BUG-002/quantity-increase-failed.png)
  - Trace cục bộ (gitignored): `reports/validation/stage8/buggy-chromium/artifacts/tests-ui-test-product-py-test-product-quantity-increase-decrease-value-updated-chromium/trace-2.zip`
- **Severity và lý do phân loại:** **Trung bình (Medium)** – Làm hỏng nút thao tác chuẩn của người dùng khi chọn số lượng mua, tuy nhiên người dùng vẫn có thể nhập số trực tiếp vào ô input nên còn workaround.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện ổn định qua BUGGY Public cục bộ (Stage 8, Stage 9B.5) và BUGGY Docker CI (Run #5, Run #8).

---

### BUG-003 – Line total trong giỏ hàng luôn hiển thị `$00.00`

- **Bug ID:** `BUG-003`
- **Tiêu đề:** Cột thành tiền từng dòng (`line-price`) trong giỏ hàng luôn hiển thị `$00.00` khi thêm mới hoặc cập nhật số lượng sản phẩm.
- **Chức năng:** Giỏ hàng & Thanh toán (`/checkout`, bước Cart).
- **Môi trường:** `BUGGY` (`https://with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`).
- **Điều kiện tiên quyết:** Giỏ hàng trống; có ít nhất một sản phẩm còn hàng chọn động qua API (ví dụ `Combination Pliers`, đơn giá `$14.15`, hoặc `Thor Hammer`, đơn giá `$11.14`).
- **Các bước tái hiện:**
  1. Mở trang chi tiết sản phẩm còn hàng và bấm `Add to cart`.
  2. Chờ badge giỏ hàng tăng lên `1`, sau đó mở trang giỏ hàng (`/checkout`).
  3. Kiểm tra cột đơn giá (`[data-test="product-price"]`), cột thành tiền dòng (`[data-test="line-price"]`) và tổng giỏ hàng (`[data-test="cart-total"]`).
  4. (Kịch bản cập nhật số lượng): Đổi số lượng từ `1` lên `2` và nhấn `Tab` rồi kiểm tra lại `line-price`.
- **Dữ liệu kiểm thử:** `Combination Pliers` (`$14.15`, SL `1` và `2`); `Thor Hammer` (`$11.14`, SL `1` trong BDD).
- **Expected result:** `line-price` phải bằng `đơn giá × số lượng` (`$14.15` với SL 1, `$28.30` với SL 2).
- **Actual result:** Mặc dù `product-price` hiển thị `$14.15` và `cart-total` hiển thị `$14.15` (hoặc `$28.30` khi SL=2), cột `line-price` luôn hiển thị tĩnh là `$00.00`.
- **Test ID:** `TC-23`, `TC-24` (UI Cart); ngoài ra chặn `TC-15`, `TC-16` (BDD Checkout) ở bước kiểm tra giỏ hàng.
- **Pytest node ID:**
  - `tests/ui/test_cart.py::test_cart_add_product_correct_item_displayed[chromium]`
  - `tests/ui/test_cart.py::test_cart_quantity_update_recalculates_line_and_total[chromium]`
  - `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[pliers-Cash on Delivery]`
  - `tests/bdd/step_defs/test_checkout_steps.py::test_customer_purchases_an_available_product_endtoend[hammer-Bank Transfer]`
- **Kết quả PROD:** PASS (cả 4 test).
- **Kết quả BUGGY:** FAIL (cả 4 test đều thất bại tại kiểm tra `[data-test="line-price"]`).
- **Screenshot hoặc trace:**
  - Thêm mới SL 1: ![Bằng chứng BUG-003 thêm giỏ](screenshots/BUG-003/line-price-zero.png)
  - Cập nhật SL 2: ![Bằng chứng BUG-003 cập nhật SL](screenshots/BUG-003/cart-quantity-update-line-zero.png)
  - Trace Viewer trên bản trace đã sanitize từ GitHub Actions Run #8 (`buggy_target=docker`): ![Playwright Trace Viewer BUG-003 trên BUGGY Docker Run #8](screenshots/ci/trace-viewer-bug003-docker.png)
  - Trace cục bộ (gitignored): `reports/validation/stage8/buggy-chromium/artifacts/tests-ui-test-cart-py-test-cart-add-product-correct-item-displayed-chromium/trace-2.zip` và `reports/evidence/stage9b6/main-dispatch-docker/buggy-chromium/artifacts/tests-ui-test-cart-py-test-cart-add-product-correct-item-displayed-chromium/trace-2.zip`
- **Severity và lý do phân loại:** **Cao (High)** – Hiển thị sai giá trị tiền tệ trên giao diện thanh toán cốt lõi, gây mất tin cậy về tổng chi phí đơn hàng và làm sai lệch nghiệm thu E2E.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện ổn định qua BUGGY Public cục bộ (Stage 8, Stage 9B.5) và BUGGY Docker CI (Run #5, Run #8) trên cả 4 lượt test (`TC-23`, `TC-24`, `TC-15`, `TC-16`).

---

### BUG-004 – Không thể xóa sản phẩm khỏi giỏ hàng

- **Bug ID:** `BUG-004`
- **Tiêu đề:** Nhấn nút xóa (`x`) trên dòng sản phẩm trong giỏ hàng không xóa được sản phẩm khỏi giỏ.
- **Chức năng:** Giỏ hàng (`/checkout`, bước Cart).
- **Môi trường:** `BUGGY` (`https://with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`).
- **Điều kiện tiên quyết:** Giỏ hàng hiện có 1 sản phẩm còn hàng vừa được thêm từ trang chi tiết sản phẩm.
- **Các bước tái hiện:**
  1. Thêm một sản phẩm còn hàng vào giỏ hàng (`cart-quantity` = `'1'`).
  2. Mở trang giỏ hàng (`/checkout`).
  3. Kiểm tra có 1 dòng sản phẩm (`[data-test="product-title"]`).
  4. Nhấn nút xóa dòng sản phẩm (`tbody tr a.btn-danger`).
- **Dữ liệu kiểm thử:** `Combination Pliers` (`id=1`), số lượng `1`.
- **Expected result:** Dòng sản phẩm biến mất khỏi bảng giỏ hàng (`count == 0`), badge giỏ hàng biến mất và hiển thị thông báo `"The cart is empty. Nothing to display."`.
- **Actual result:** Sản phẩm vẫn giữ nguyên trong bảng giỏ hàng (`[data-test="product-title"]` count = `1`) và badge giỏ hàng vẫn hiển thị `1`.
- **Test ID:** `TC-25`.
- **Pytest node ID:** `tests/ui/test_cart.py::test_cart_remove_product_clears_cart[chromium]`
- **Kết quả PROD:** PASS.
- **Kết quả BUGGY:** FAIL.
- **Screenshot hoặc trace:**
  - Bằng chứng công khai: ![Bằng chứng BUG-004](screenshots/BUG-004/remove-product-failed.png)
  - Trace cục bộ (gitignored): `reports/validation/stage8/buggy-chromium/artifacts/tests-ui-test-cart-py-test-cart-remove-product-clears-cart-chromium/trace-2.zip`
- **Severity và lý do phân loại:** **Cao (High)** – Người dùng không thể loại bỏ sản phẩm đã chọn nhầm trước khi thanh toán.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện ổn định qua BUGGY Public cục bộ (Stage 8, Stage 9B.5) và BUGGY Docker CI (Run #5, Run #8).

---

### BUG-005 – Trang Profile hiển thị sai First Name (bị hoán đổi với Last Name)

- **Bug ID:** `BUG-005`
- **Tiêu đề:** Ô nhập First Name trên trang hồ sơ người dùng hiển thị giá trị Last Name thay vì First Name đã đăng ký.
- **Chức năng:** Hồ sơ tài khoản (`/account/profile`).
- **Môi trường:** `BUGGY` (`https://with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`).
- **Điều kiện tiên quyết:** Đã đăng ký tài khoản cô lập và đăng nhập hợp lệ qua UI/Storage State.
- **Các bước tái hiện:**
  1. Đăng ký tài khoản mới với `first_name="Automation"`, `last_name="Tester"`.
  2. Đăng nhập và điều hướng tới `/account`, sau đó nhấn vào mục `Profile` (`/account/profile`).
  3. Quan sát giá trị hiển thị tại `[data-test="email"]`, `[data-test="first-name"]` và `[data-test="last-name"]`.
- **Dữ liệu kiểm thử:** Tài khoản phiên kiểm thử (`first_name="Automation"`, `last_name="Tester"`, `email="toolshop-<uuid>@example.com"`).
- **Expected result:** Ô First Name (`[data-test="first-name"]`) hiển thị `"Automation"` và ô Last Name (`[data-test="last-name"]`) hiển thị `"Tester"`.
- **Actual result:** Ô `email` hiển thị đúng email đã đăng ký, nhưng ô `First Name` (`[data-test="first-name"]`) lại hiển thị `"Tester"` trong khi ô `Last Name` hiển thị `"Automation"` (kèm quan sát trong DOM/ảnh: ô `City` hiển thị `"City not found"`).
- **Test ID:** `TC-18`.
- **Pytest node ID:** `tests/ui/test_account.py::test_account_profile_displays_registered_user_details[chromium]`
- **Kết quả PROD:** PASS.
- **Kết quả BUGGY:** FAIL.
- **Screenshot hoặc trace:**
  - Bằng chứng công khai: ![Bằng chứng BUG-005](screenshots/BUG-005/profile-first-name-swapped.png)
  - Trace cục bộ (gitignored): `reports/validation/stage8/buggy-chromium/artifacts/tests-ui-test-account-py-test-account-profile-displays-registered-user-details-chromium/trace.zip`
- **Severity và lý do phân loại:** **Cao (High)** – Hiển thị sai lệch dữ liệu họ tên người dùng trong trang quản lý tài khoản và có thể làm sai lệch dữ liệu khi người dùng bấm cập nhật hồ sơ.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện ổn định qua BUGGY Public cục bộ (Stage 8, Stage 9B.5) và BUGGY Docker CI (Run #5, Run #8).

---

### BUG-006 – Form Contact không nhận Subject đã chọn

- **Bug ID:** `BUG-006`
- **Tiêu đề:** Form Contact báo lỗi `"Subject is required"` và không gửi được dù đã chọn giá trị Subject hợp lệ.
- **Chức năng:** Biểu mẫu liên hệ (`/contact`).
- **Môi trường:** `BUGGY` (`https://with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`).
- **Điều kiện tiên quyết:** Trang `/contact` đang mở; tệp đính kèm hợp lệ kích thước `0` byte (`empty-attachment.txt`) được tạo tạm thời.
- **Các bước tái hiện:**
  1. Mở trang `/contact`.
  2. Điền đầy đủ `First name`, `Last name`, `Email address`, chọn Subject `"Customer service"`, và nhập `Message` tối thiểu 50 ký tự.
  3. Đính kèm tệp `empty-attachment.txt` (`0` byte).
  4. Nhấn nút `Send` (`[data-test="contact-submit"]`).
- **Dữ liệu kiểm thử:** Từ [contact_data.json](../data/contact_data.json) (`first_name="Automation"`, `last_name="Tester"`, `email="automation.contact@example.com"`, `subject="Customer service"`, `message` dài 81 ký tự) + tệp `empty-attachment.txt` (`0` byte).
- **Expected result:** Form gửi thành công và hiển thị thông báo `"Thanks for your message! We will contact you shortly."`.
- **Actual result:** Mặc dù combobox Subject đang chọn `"Customer service"` và tệp `empty-attachment.txt` đã đính kèm, sau khi nhấn `Send` hệ thống vẫn hiện cảnh báo `"Subject is required"` và không hiển thị thông báo gửi thành công.
- **Test ID:** `TC-27`.
- **Pytest node ID:** `tests/ui/test_contact.py::test_contact_form_valid_submission_with_empty_attachment_succeeds[chromium]`
- **Kết quả PROD:** PASS.
- **Kết quả BUGGY:** FAIL.
- **Screenshot hoặc trace:**
  - Bằng chứng công khai: ![Bằng chứng BUG-006](screenshots/BUG-006/contact-subject-required.png)
  - Trace cục bộ (gitignored): `reports/validation/stage8/buggy-chromium/artifacts/tests-ui-test-contact-py-test-contact-form-valid-submission-with-empty-attachment-succeeds-chromium/trace.zip`
- **Severity và lý do phân loại:** **Cao (High)** – Chặn hoàn toàn luồng gửi yêu cầu hỗ trợ của khách hàng ngay cả khi điền đúng toàn bộ trường bắt buộc.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện ổn định qua BUGGY Public cục bộ (Stage 8, Stage 9B.5) và BUGGY Docker CI (Run #5, Run #8).

---

### BUG-007 – API cập nhật profile (`PUT /users/{id}`) trả thành công nhưng không lưu First Name mới

- **Bug ID:** `BUG-007`
- **Tiêu đề:** Endpoint `PUT /users/{id}` trả về HTTP `200` với `{"success": true}` nhưng giá trị `first_name` mới không được lưu lại khi truy vấn `GET /users/me`.
- **Chức năng:** Cập nhật thông tin hồ sơ khách hàng qua API (`PUT /users/{id}`, `GET /users/me`).
- **Môi trường:** `BUGGY` (`https://api-with-bugs.practicesoftwaretesting.com`).
- **Điều kiện tiên quyết:** Một tài khoản khách hàng cô lập mới được tạo qua `user_factory(with_token=True)` với `first_name="Automation"` và token Bearer hợp lệ.
- **Các bước tái hiện:**
  1. Lấy `user_id` của tài khoản cô lập vừa đăng ký.
  2. Gửi `PUT /users/{user_id}` kèm Bearer token và payload profile hợp lệ với `first_name` mới dạng `"Updated<hex>"`.
  3. Kiểm tra response trả về HTTP `200` và `success == true`.
  4. Gửi tiếp `GET /users/me` với cùng token để đối chiếu giá trị `first_name` đã lưu.
- **Dữ liệu kiểm thử:** Payload hồ sơ từ `isolated_authenticated_api` với `first_name` mới (lần chạy Stage 8: `"Updated8ca90d"`).
- **Expected result:** `PUT /users/{id}` trả về `200 {"success": true}` và `GET /users/me` trả về `first_name` đúng với giá trị mới (`"Updated8ca90d"`).
- **Actual result:** `PUT /users/{id}` trả về `200 {"success": true}`, nhưng `GET /users/me` ngay sau đó vẫn trả về `first_name == "Automation"` (dữ liệu cập nhật không được ghi bền vững).
- **Test ID:** `TC-07`.
- **Pytest node ID:** `tests/api/test_auth.py::test_profile_update_first_name_persists_changes`
- **Kết quả PROD:** PASS.
- **Kết quả BUGGY:** FAIL (`AssertionError: assert 'Automation' == 'Updated...'`).
- **Screenshot hoặc trace:**
  - Ảnh Trace Viewer từ bản sao đã sanitize (`PUT` payload, `PUT` response và `GET /users/me` response):
    - ![Payload PUT /users/20 gửi Updated8ca90d](screenshots/BUG-007/api-profile-update-put-payload.png)
    - ![Phản hồi PUT /users/20 trả success true](screenshots/BUG-007/api-profile-update-put-response.png)
    - ![Phản hồi GET /users/me vẫn giữ Automation](screenshots/BUG-007/api-profile-update-get-me-response.png)
  - Tóm tắt JSON đã làm sạch: [api-profile-update-evidence.json](screenshots/BUG-007/api-profile-update-evidence.json)
  - Raw trace cục bộ (gitignored): `reports/validation/stage8/buggy-chromium/artifacts/tests-api-test-auth-py-test-profile-update-first-name-persists-changes/trace-1..3.zip`
- **Severity và lý do phân loại:** **Cao (High)** – Trả về trạng thái thành công giả (`200 {"success": true}`) dù thay đổi dữ liệu không được lưu xuống hệ thống, gây mất dữ liệu cập nhật của người dùng.
- **Trạng thái tái hiện:** Đã xác minh và tái hiện ổn định qua BUGGY Public cục bộ (Stage 8, Stage 9B.5) và BUGGY Docker CI (Run #5, Run #8) ở API `PUT /users/{id}` -> `GET /users/me` cũng như lớp API trên BUGGY Public CI (Run #6, Run #7).

---

## 3. Các trường hợp không tính là lỗi riêng biệt hoặc đã loại trừ

1. **Lỗi lộ `password` trên `GET /users/me` (`TC-03`):** Chung nguyên nhân/dòng lỗi làm lộ trường nhạy cảm trong serialize user với `BUG-001`, không tách thành lỗi độc lập thứ 8.
2. **Thất bại tại giỏ hàng trong 2 kịch bản BDD Checkout (`TC-15`, `TC-16`):** Đều dừng ở assertion kiểm tra `[data-test="line-price"]` hiển thị `$00.00`, trùng hoàn toàn với `BUG-003`.
3. **Lỗi hạ tầng Cloudflare Turnstile trên GitHub Actions BUGGY Public (Run #6 và Run #7):**
   - Trong [Run #6](https://github.com/huyhoang2k5/toolshop-automation/actions/runs/47272272934) (`47272272934`) và [Run #7](https://github.com/huyhoang2k5/toolshop-automation/actions/runs/47274262148) (`47274262148`), job `BUGGY Regression (chromium)` chạy với `BUGGY_TARGET=public` ghi nhận **`27 failed, 11 passed, 3 errors`**:
     - **14/14 API tests** (`https://api-with-bugs.practicesoftwaretesting.com`) chạy bình thường không bị chặn (`11 PASSED`, `3 FAILED` tái hiện đúng `BUG-001` và `BUG-007`).
     - **27/27 UI & BDD tests** (`24 FAILED` + `3 setup ERROR` timeout chờ `get_by_test_id("email")` trong `tests/ui/test_account.py` và `tests/ui/test_auth.py`) bị chặn khi trình duyệt trên runner GitHub Actions tải `https://with-bugs.practicesoftwaretesting.com/` do Cloudflare trả về trang **"Performing security verification / Verify you are human"** (`HTTP 403`, header `cf-mitigated=challenge`).
   - Công cụ `utils.ci_diagnostics` phân loại chính xác các lượt này là **`INFRASTRUCTURE FAILURE`** (`BUGGY PUBLIC CI BLOCKED BY INFRASTRUCTURE`) chứ **không** gán nhầm thành lỗi nghiệp vụ mới.
   - Bằng chứng chụp từ artifact thực tế của Run #7 và tóm tắt Run #7:
     - ![Cloudflare Turnstile trên BUGGY Public Run #7](screenshots/ci/run7-cloudflare-turnstile.png)
     - ![Phân loại hạ tầng Run #7 trên GitHub Actions](screenshots/ci/run7-public-cloudflare-summary.png)
4. **Đối chứng ổn định trên môi trường BUGGY Docker (Run #5 và Run #8) & BUGGY Public cục bộ (Stage 9B.5 Run 2):**
   - Khi không bị Cloudflare Turnstile trên Azure IP chặn: cả chạy **cục bộ BUGGY Public** (Stage 9B.5 Run 2: `155.94s`) và **GitHub Actions `workflow_dispatch` (`buggy_target=docker`, Run #5: `46.27s`, Run #8: `46.87s`)** đều cho kết quả đồng nhất **`30 passed, 11 failed, 0 error`**, khớp đúng **7 lỗi nghiệp vụ `BUG-001`..`BUG-007`**.
   - ![Báo cáo HTML BUGGY Docker Run #8 với 11 Failed, 30 Passed](screenshots/ci/run8-buggy-docker-report.png)
5. **Các sự cố mạng/hạ tầng tạm thời khác:** Lỗi `HTTP 522` Cloudflare origin timeout trên `with-bugs.practicesoftwaretesting.com` từng ghi nhận ở Run 1 cục bộ Stage 9B.5 (`13 failed, 28 passed`), `ECONNRESET`, hoặc lỗi TLS proxy trên Firefox/WebKit tại máy cục bộ đều là sự cố hạ tầng, không tính là lỗi nghiệp vụ Toolshop.

---

## 4. Hướng dẫn tái hiện lỗi (Bug Reproduction Guide)

Mục này cung cấp quy trình chuẩn để bất kỳ thành viên hoặc người đánh giá nào cũng có thể tự tái hiện nhanh **7/7 lỗi nghiệp vụ (`BUG-001`..`BUG-007`)**, đối chiếu trực tiếp giữa môi trường **PROD (PASS)** và **BUGGY (FAIL)**, cũng như kiểm tra bằng chứng Trace Viewer an toàn.

### 4.1. Chuẩn bị môi trường cục bộ

1. **Cài đặt thư viện Python và trình duyệt Playwright:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   playwright install chromium
   ```

2. **Kiểm tra cấu hình môi trường mẫu:**
   - Bộ kiểm thử tự động chuyển đổi giữa **PROD** (`https://practicesoftwaretesting.com`) và **BUGGY** (`https://with-bugs.practicesoftwaretesting.com`, `ROUTE_PREFIX=/#`) thông qua cờ `--env=prod` hoặc `--env=buggy`.
   - Có thể tham khảo `.env.example` (PROD) và `.env.buggy.example` (BUGGY); không commit tệp `.env` thật lên Git.

### 4.2. Tái hiện nhanh từng lỗi bằng Pytest (Khuyến nghị)

Nguyên tắc đối chứng: chạy **cùng một node ID** trên `--env=prod` (kỳ vọng **PASSED**) rồi chạy lại trên `--env=buggy` (kỳ vọng **FAILED** đúng dấu hiệu lỗi).

| Bug ID | Lệnh tái hiện trên BUGGY | Kết quả kỳ vọng trên PROD | Dấu hiệu thất bại trên BUGGY |
|---|---|---|---|
| `BUG-001` | `pytest tests/api/test_registration.py::test_registration_valid_data_account_created tests/api/test_auth.py::test_profile_valid_token_user_details_returned --env=buggy -v` | `2 passed` | `2 failed` – thông báo `Security violation: ... exposes password field` |
| `BUG-002` | `pytest tests/ui/test_product.py::test_product_quantity_increase_decrease_value_updated --env=buggy --browser chromium -v` | `1 passed` | `1 failed` – ô `[data-test="quantity"]` giữ nguyên `'1'` sau khi bấm `+` |
| `BUG-003` | `pytest tests/ui/test_cart.py::test_cart_add_product_correct_item_displayed tests/ui/test_cart.py::test_cart_quantity_update_recalculates_line_and_total tests/bdd/step_defs/test_checkout_steps.py --env=buggy --browser chromium -v` | `4 passed` | `4 failed` – cột `[data-test="line-price"]` luôn hiển thị `$00.00` |
| `BUG-004` | `pytest tests/ui/test_cart.py::test_cart_remove_product_clears_cart --env=buggy --browser chromium -v` | `1 passed` | `1 failed` – sản phẩm vẫn còn trong bảng giỏ hàng sau khi bấm nút xóa |
| `BUG-005` | `pytest tests/ui/test_account.py::test_account_profile_displays_registered_user_details --env=buggy --browser chromium -v` | `1 passed` | `1 failed` – `[data-test="first-name"]` hiển thị Last Name (`Tester`) thay vì First Name (`Automation`) |
| `BUG-006` | `pytest tests/ui/test_contact.py::test_contact_form_valid_submission_with_empty_attachment_succeeds --env=buggy --browser chromium -v` | `1 passed` | `1 failed` – hiển thị cảnh báo `"Subject is required"` dù đã chọn `"Customer service"` |
| `BUG-007` | `pytest tests/api/test_auth.py::test_profile_update_first_name_persists_changes --env=buggy -v` | `1 passed` | `1 failed` – `PUT /users/{id}` trả `200 {"success": true}` nhưng `GET /users/me` vẫn giữ `first_name` cũ |

Chạy đối chứng toàn bộ bộ kiểm thử (41 lượt thực thi):

```bash
# 1. Đối chứng trên PROD (kỳ vọng: 41 passed)
pytest --env=prod --browser chromium -n 2 --html=reports/prod-report.html --self-contained-html

# 2. Tái hiện toàn bộ 7 lỗi trên BUGGY (kỳ vọng: 30 passed, 11 failed, 0 error; KHÔNG dùng --reruns)
pytest --env=buggy --browser chromium --html=reports/buggy-report.html --self-contained-html
```

Chạy riêng từng lớp kiểm thử do thành viên API & BDD phụ trách:

```bash
# Lớp API trên PROD (kỳ vọng: 14 passed) và BUGGY (kỳ vọng: 11 passed, 3 failed -> BUG-001 & BUG-007)
pytest tests/api/ --env=prod -v
pytest tests/api/ --env=buggy -v

# Lớp BDD Checkout End-to-End trên PROD (kỳ vọng: 2 passed) và BUGGY (kỳ vọng: 2 failed -> BUG-003)
pytest tests/bdd/ --env=prod --browser chromium -v
pytest tests/bdd/ --env=buggy --browser chromium -v
```

### 4.3. Tái hiện thủ công nhanh lớp API bằng `curl` (`BUG-001` & `BUG-007`)

Có thể kiểm chứng trực tiếp phản hồi thô từ API BUGGY (`https://api-with-bugs.practicesoftwaretesting.com`) mà không cần mở trình duyệt:

```bash
# Bước 1: Đăng ký tài khoản mới trên BUGGY (tái hiện BUG-001: response JSON chứa khóa "password")
EMAIL="repro-$(date +%s)@example.com"
curl -s -X POST "https://api-with-bugs.practicesoftwaretesting.com/users/register" \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -d "{
    \"first_name\": \"Automation\",
    \"last_name\": \"Tester\",
    \"address\": \"Damrak 12\",
    \"city\": \"Amsterdam\",
    \"state\": \"North Holland\",
    \"country\": \"Netherlands\",
    \"postcode\": \"1012AB\",
    \"phone\": \"0123456789\",
    \"dob\": \"1990-01-01\",
    \"email\": \"$EMAIL\",
    \"password\": \"StrongPass!12345\"
  }" | python3 -m json.tool
```

> **Quan sát `BUG-001`:** JSON phản hồi HTTP `201` trên BUGGY chứa trường `"password"` dạng chuỗi băm; trên `https://api.practicesoftwaretesting.com/users/register` (PROD) trường này hoàn toàn không xuất hiện.
> **Lưu ý:** Sau khi đăng nhập (`POST /users/login`) lấy `access_token` và gọi `PUT /users/{id}` với `first_name` mới rồi gọi lại `GET /users/me`, `first_name` vẫn giữ nguyên `"Automation"` (`BUG-007`).

### 4.4. Xử lý khi BUGGY Public bị Cloudflare Turnstile chặn & dùng Docker cục bộ

- Trên một số dải IP cloud/CI (như GitHub-hosted runner), trang UI `https://with-bugs.practicesoftwaretesting.com` có thể trả về màn hình xác minh Cloudflare Turnstile (`HTTP 403`, header `cf-mitigated=challenge`). Trong trường hợp đó:
  1. **Lớp API (`tests/api/`)** vẫn chạy trực tiếp không bị chặn (`11 passed, 3 failed` cho `BUG-001` và `BUG-007`).
  2. Để tái hiện đủ cả **7/7 lỗi (UI + API + BDD)** không phụ thuộc Cloudflare, khởi chạy bản Docker BUGGY cục bộ trong thư mục `toolshop/`:

     ```bash
     # Khởi chạy Toolshop BUGGY Docker (image sprint5-with-bugs:2.5)
     cd toolshop
     WEB_IMAGE_TAG=sprint5-with-bugs:2.5 API_IMAGE_TAG=sprint5-with-bugs:2.5 docker compose up -d
     cd ..

     # Chờ ứng dụng sẵn sàng rồi chạy bộ kiểm thử trỏ vào localhost
     python -m utils.wait_for_app --base-url http://localhost:4200 --api-url http://localhost:8091
     TEST_ENV=buggy BASE_URL=http://localhost:4200 API_URL=http://localhost:8091 ROUTE_PREFIX=/# \
       pytest --env=buggy --browser chromium -v
     ```

### 4.5. Xem Playwright Trace và làm sạch dữ liệu nhạy cảm trước khi chia sẻ

- Nhờ cấu hình `--tracing=retain-on-failure --screenshot=only-on-failure` trong `pytest.ini`, mỗi test thất bại tự động lưu ảnh chụp màn hình và tệp `trace.zip` trong thư mục `test-results/`.
- Mở Trace Viewer để soi từng bước UI, DOM snapshot và request/response mạng:

  ```bash
  playwright show-trace test-results/<ten-thu-muc-test>/trace.zip
  ```

- **Bắt buộc trước khi gửi hoặc lưu trữ báo cáo/trace:** chạy tiện ích làm sạch dữ liệu nhạy cảm để che JWT token, mật khẩu và cookie:

  ```bash
  python -m utils.sanitize_artifacts test-results --strict
  ```
