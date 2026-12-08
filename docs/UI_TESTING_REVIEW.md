# BÁO CÁO RÀ SOÁT VÀ CẢI TIẾN KIỂM THỬ GIAO DIỆN (UI TESTING)

## 1. Tổng quan

Tài liệu này trình bày quá trình rà soát, cải tiến và kiểm thử hồi quy bộ kiểm thử giao diện người dùng (UI Testing) trong dự án Toolshop Automation.

**Phạm vi công việc:**
- Kiểm thử giao diện người dùng (UI Testing).
- Kiểm thử dựa trên dữ liệu (Data-driven Testing).
- Giả lập và kiểm soát yêu cầu mạng (Network Mocking).
- Kiểm thử hồi quy (Regression Testing).
- Ghi nhận và hỗ trợ xác minh lỗi giao diện (UI Bug Evidence).

**Công nghệ sử dụng:**
- Python 3.13.12.
- Pytest 9.2.0.
- Playwright.
- Trình duyệt Chromium.
- pytest-bdd.

**Môi trường kiểm thử:** PROD
**Trình duyệt:** Chromium.

## 2. Cấu trúc bộ kiểm thử giao diện

Bộ kiểm thử giao diện được tổ chức thành 7 file tương ứng với các nhóm chức năng của hệ thống.

| File kiểm thử | Số lượt kiểm thử | Phạm vi kiểm thử chính |
|---|---:|---|
| `test_home.py` | 9 | Hiển thị danh sách sản phẩm, tìm kiếm, sắp xếp, thanh lọc giá và điều hướng |
| `test_product.py` | 3 | Thông tin chi tiết sản phẩm, điều chỉnh số lượng, trạng thái hết hàng |
| `test_cart.py` | 3 | Thêm sản phẩm, cập nhật số lượng và xóa sản phẩm khỏi giỏ hàng |
| `test_auth.py` | 4 | Đăng nhập hợp lệ, đăng nhập không hợp lệ và đăng xuất |
| `test_account.py` | 2 | Tái sử dụng phiên đăng nhập và hiển thị thông tin hồ sơ |
| `test_contact.py` | 2 | Kiểm tra dữ liệu bắt buộc, gửi biểu mẫu và tải tệp đính kèm |
| `test_network.py` | 2 | Chặn yêu cầu hình ảnh và giả lập API trả về danh sách sản phẩm rỗng |
| **Tổng cộng** | **25** | |

## 3. Nội dung rà soát và cải tiến

### 3.1. Kiểm thử giao diện người dùng (UI Testing)

Các kiểm thử giao diện tập trung xác minh hệ thống hoạt động đúng theo góc nhìn của người sử dụng.

Các chức năng đã được kiểm thử bao gồm:

- Hiển thị danh sách sản phẩm trên trang chủ.
- Tìm kiếm sản phẩm với từ khóa hợp lệ và không có kết quả.
- Sắp xếp sản phẩm theo giá tăng dần và giảm dần.
- Điều chỉnh thanh lọc giá sản phẩm.
- Hiển thị thông tin chi tiết sản phẩm.
- Tăng và giảm số lượng sản phẩm.
- Thêm, cập nhật và xóa sản phẩm trong giỏ hàng.
- Đăng nhập, đăng xuất và kiểm tra quyền truy cập.
- Hiển thị thông tin hồ sơ người dùng.
- Kiểm tra biểu mẫu liên hệ.

**Các nội dung được cải tiến:**

- Chuẩn hóa mô tả kiểm thử theo ba thành phần: Mục tiêu, Điều kiện tiên quyết và Kết quả mong đợi.
- Cải thiện cách đặt tên hàm kiểm thử để dễ nhận biết chức năng.
- Tổ chức mã kiểm thử thành các bước rõ ràng: khởi tạo, thao tác và xác minh.
- Bổ sung thông báo lỗi cho các phép kiểm tra quan trọng.
- Tái sử dụng các hàm khởi tạo Page Object để hạn chế mã lặp.

### 3.2. Kiểm thử dựa trên dữ liệu (Data-driven Testing)

Các kiểm thử tham số hóa (Parameterized Testing) được sử dụng để kiểm tra nhiều trường hợp dữ liệu mà không cần viết lại cùng một logic kiểm thử.

Một số trường hợp tiêu biểu:

- Tìm kiếm sản phẩm với các từ khóa `pliers` và `hammer`.
- Đăng nhập không hợp lệ với email không tồn tại và mật khẩu sai.
- Sắp xếp sản phẩm theo giá tăng dần và giảm dần.

Phương pháp này giúp:
- Tăng khả năng mở rộng bộ kiểm thử.
- Hạn chế trùng lặp mã nguồn.
- Dễ dàng bổ sung các bộ dữ liệu kiểm thử mới.
- Kiểm tra nhiều tình huống đầu vào trong cùng một hàm kiểm thử.

### 3.3. Giả lập yêu cầu mạng (Network Mocking)

File `test_network.py` triển khai hai tình huống giả lập mạng bằng Playwright.

**Trường hợp 1: Chặn yêu cầu tải hình ảnh**

Playwright sử dụng cơ chế `page.route()` để chặn các yêu cầu có loại tài nguyên là hình ảnh và hủy yêu cầu bằng `route.abort()`. Các yêu cầu tài nguyên khác vẫn được tiếp tục bình thường.

Các nội dung được xác minh:

- Yêu cầu tải hình ảnh được chặn thành công.
- Tên và giá sản phẩm vẫn hiển thị.
- Chức năng điều hướng đến trang chi tiết sản phẩm vẫn hoạt động.
- Mô tả sản phẩm và điều khiển số lượng vẫn hiển thị.
- Không phát sinh lỗi JavaScript chưa được xử lý trong trang.

**Trường hợp 2: Giả lập API trả về danh sách sản phẩm rỗng**

Playwright chặn yêu cầu đến API danh sách sản phẩm và trả về phản hồi HTTP 200 với dữ liệu sản phẩm rỗng.

Các nội dung được xác minh:

- Yêu cầu API được chặn thành công.
- Mã trạng thái phản hồi là HTTP 200.
- Trường `data` là danh sách rỗng và `total = 0`.
- Không hiển thị thẻ sản phẩm và phân trang.
- Các thành phần tải dữ liệu không còn xuất hiện.
- Các điều khiển tìm kiếm và sắp xếp vẫn hiển thị.

Sau khi hoàn thành mỗi kiểm thử, route đã đăng ký được gỡ bỏ để hạn chế ảnh hưởng đến các kiểm thử khác.

### 3.4. Kiểm thử hồi quy (Regression Testing)

Kiểm thử hồi quy được thực hiện bằng cách chạy đồng thời toàn bộ các file kiểm thử giao diện trong cùng một phiên thực thi.

**Lệnh thực thi:**

```bash
python -m pytest tests/ui/ --env=prod --browser chromium -v
```

Việc chạy toàn bộ bộ kiểm thử giúp phát hiện các vấn đề có thể phát sinh do:
- Trạng thái dùng chung giữa các test case.
- Phiên đăng nhập và xác thực.
- Dữ liệu kiểm thử.
- Thứ tự thực thi các kiểm thử.
- Các thay đổi có thể ảnh hưởng đến chức năng đã hoạt động trước đó.

## 4. Kết quả kiểm thử hồi quy

**Môi trường thực thi:**
- Môi trường: PROD.
- Trình duyệt: Chromium.
- Framework: Pytest và Playwright.

| Tiêu chí | Kết quả |
|---|---:|
| Tổng số test được thu thập | 25 |
| Số test thành công (Passed) | 25 |
| Số test thất bại (Failed) | 0 |
| Thời gian thực thi | 88.76 giây |
| Tỷ lệ thành công | 100% |

**Kết quả thực tế:**

```text
25 passed in 88.76s (0:01:28)
```

Toàn bộ 25 lượt kiểm thử giao diện đều thành công trong cùng một lần chạy trên môi trường PROD.

## 5. Phạm vi kiểm thử và đối chiếu lỗi giao diện

Trong tài liệu `BUG_REPORT.md` của dự án đã ghi nhận một số lỗi liên quan đến hành vi giao diện. Bảng dưới đây thể hiện mức độ bao phủ của các kiểm thử hiện tại.

| Mã lỗi | Mô tả lỗi | Phạm vi kiểm thử hiện tại |
|---|---|---|
| BUG-002 | Nút tăng số lượng sản phẩm không hoạt động | Đã có kiểm thử điều chỉnh số lượng sản phẩm |
| BUG-003 | Thành tiền của sản phẩm trong giỏ hàng hiển thị sai | Đã có kiểm thử tính toán thành tiền và tổng tiền |
| BUG-004 | Không thể xóa sản phẩm khỏi giỏ hàng | Đã có kiểm thử chức năng xóa sản phẩm |
| BUG-005 | Họ và tên người dùng bị đảo vị trí | Kiểm thử hiển thị hồ sơ có đối chiếu dữ liệu đăng ký |
| BUG-006 | Biểu mẫu liên hệ báo thiếu Subject dù đã nhập hợp lệ | Cần bổ sung kiểm thử chuyên biệt cho trường hợp Subject hợp lệ |
| BUG-007 | API báo cập nhật hồ sơ thành công nhưng First Name không được lưu | Chưa có kiểm thử giao diện chuyên biệt cho việc cập nhật và xác minh dữ liệu sau khi lưu |

**Lưu ý về kết quả xác minh lỗi:**

Kết quả 25/25 PASS được ghi nhận trên môi trường PROD. Kết quả này xác nhận các tình huống kiểm thử đã thực hiện hoạt động đúng trong môi trường đó, nhưng không đồng nghĩa với việc tất cả lỗi trong bảng đã được tái hiện hoặc xác nhận khắc phục trên môi trường BUGGY.

Việc xác minh các lỗi cần được thực hiện riêng trên môi trường BUGGY và lưu lại bằng chứng tương ứng.

## 6. Hạn chế và hướng cải tiến

Một số nội dung cần tiếp tục hoàn thiện trong các giai đoạn tiếp theo:

1. Bổ sung kiểm thử cập nhật hồ sơ người dùng, kiểm tra dữ liệu sau khi lưu và tải lại trang.
2. Bổ sung kiểm thử biểu mẫu liên hệ với Subject hợp lệ để xác minh lỗi BUG-006.
3. Tiến hành xác minh các lỗi giao diện trên môi trường BUGGY và lưu ảnh chụp màn hình hoặc trace làm bằng chứng.
4. Mở rộng dữ liệu kiểm thử cho chức năng tìm kiếm, đăng nhập và xác thực biểu mẫu.
5. Tiếp tục cải thiện tính độc lập giữa các test case, đặc biệt đối với trạng thái đăng nhập, dữ liệu và route giả lập.
6. Tích hợp chạy kiểm thử hồi quy vào quy trình CI/CD để phát hiện lỗi sớm.

## 7. Kết luận

Quá trình rà soát và cải tiến bộ kiểm thử giao diện đã được thực hiện trên 7 file, bao gồm tổng cộng 25 lượt kiểm thử.

Các nội dung công việc tập trung vào kiểm thử hành vi giao diện, kiểm thử dựa trên dữ liệu, giả lập yêu cầu mạng và kiểm thử hồi quy.

Kết quả chạy kiểm thử hồi quy trên môi trường PROD:

**25 Passed, 0 Failed, trong 88.76 giây.**

Kết quả cho thấy toàn bộ các tình huống kiểm thử giao diện đã thực hiện đều hoạt động thành công trong môi trường được kiểm tra. Các lỗi đã ghi nhận trên môi trường BUGGY vẫn cần được xác minh riêng để hoàn thiện bằng chứng kiểm thử và đánh giá chất lượng hệ thống.