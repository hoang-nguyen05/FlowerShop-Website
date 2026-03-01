# Cửa Hàng Hoa Tươi - Flower Shop Website

## Giới thiệu
Đây là một ứng dụng web bán hoa tươi được xây dựng bằng Python với framework Flask. Ứng dụng cung cấp đầy đủ các tính năng cho một cửa hàng hoa trực tuyến, bao gồm quản lý sản phẩm, người dùng, đơn hàng và nhiều tính năng khác.

## Công nghệ sử dụng
- **Backend**: Python, Flask
- **Frontend**: HTML, CSS, JavaScript, Bootstrap 5
- **Database**: SQLite (có thể mở rộng sang PostgreSQL/MySQL)
- **Template Engine**: Jinja2
- **Thư viện hỗ trợ**: Flask-SQLAlchemy, Flask-Login, Werkzeug

## Tính năng

### 1. Xác thực & phân quyền
- Đăng ký, đăng nhập, đăng xuất người dùng
- Quản lý hồ sơ người dùng
- Phân quyền người dùng (Khách hàng, Quản trị viên)
- Quản lý vai trò và quyền truy cập

### 2. Quản lý sản phẩm
- CRUD sản phẩm (Tạo, Xem, Sửa, Xóa)
- Quản lý danh mục sản phẩm
- Quản lý hình ảnh sản phẩm
- Tìm kiếm, lọc và sắp xếp sản phẩm

### 3. Quản lý đơn hàng
- Giỏ hàng (thêm, sửa, xóa sản phẩm)
- Quy trình thanh toán
- Theo dõi trạng thái đơn hàng
- Hủy đơn hàng (cho người dùng và quản trị viên)

### 4. Đánh giá sản phẩm
- Người dùng có thể đánh giá sản phẩm
- Quản trị viên duyệt đánh giá
- Hiển thị trung bình đánh giá

### 5. Thống kê & báo cáo
- Biểu đồ doanh thu theo ngày
- Biểu đồ số lượng đơn hàng
- Sản phẩm bán chạy
- Trạng thái đơn hàng

### 6. Quản trị hệ thống
- Quản lý người dùng
- Quản lý sản phẩm
- Quản lý đơn hàng
- Quản lý danh mục
- Quản lý đánh giá

## Cài đặt

### Yêu cầu hệ thống
- Python 3.7 trở lên
- pip (Python package installer)

### Các bước cài đặt

1. **Clone hoặc tải về dự án**

2. **Tạo môi trường ảo (virtual environment)**:
   ```bash
   python -m venv venv
   ```

3. **Kích hoạt môi trường ảo**:
   - Trên Windows:
     ```bash
     venv\Scripts\activate
     ```
   - Trên macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Cài đặt các thư viện cần thiết**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Chạy ứng dụng**:
   ```bash
   python run.py
   ```

6. **Truy cập ứng dụng**:
   - Mở trình duyệt và truy cập: `http://localhost:5000`

## Tài khoản mặc định
- **Quản trị viên**:
  - Username: `admin`
  - Password: `admin123`

## Cấu trúc thư mục
```
FlowerShopWebsite/
│
├── app/                    # Thư mục chứa mã nguồn chính
│   ├── __init__.py         # Khởi tạo Flask app
│   ├── models.py           # Định nghĩa các mô hình dữ liệu
│   ├── main.py             # Route trang chủ và các trang tĩnh
│   ├── auth.py             # Route xác thực người dùng
│   ├── products.py         # Route quản lý sản phẩm
│   ├── orders.py           # Route quản lý đơn hàng
│   ├── admin.py            # Route quản trị
│   └── api.py              # Route API
│
├── templates/              # Thư mục chứa các template HTML
│   ├── base.html           # Template cơ sở
│   ├── index.html          # Trang chủ
│   ├── auth/               # Template xác thực
│   ├── products/           # Template sản phẩm
│   ├── orders/             # Template đơn hàng
│   └── admin/              # Template quản trị
│
├── static/                 # Thư mục chứa tài nguyên tĩnh
│   ├── css/                # File CSS
│   ├── js/                 # File JavaScript
│   └── images/             # Hình ảnh
│
├── requirements.txt        # Danh sách thư viện cần thiết
├── run.py                  # File chạy ứng dụng
└── README.md               # Tài liệu hướng dẫn
```

## Cơ sở dữ liệu
- Ứng dụng sử dụng SQLite làm cơ sở dữ liệu mặc định
- Các bảng chính:
  - Users: Thông tin người dùng
  - Products: Thông tin sản phẩm
  - Categories: Danh mục sản phẩm
  - Orders: Đơn hàng
  - OrderItems: Chi tiết đơn hàng
  - Reviews: Đánh giá sản phẩm

## Môi trường phát triển
- Python 3.8+
- Flask 2.3.3
- Flask-SQLAlchemy 3.0.5
- Flask-Login 0.6.3

## Hướng phát triển
- Tích hợp thanh toán trực tuyến
- Gửi email tự động
- Quản lý kho hàng nâng cao
- Tích hợp API giao hàng
- Phiên bản mobile
- Tính năng chat hỗ trợ khách hàng

## Giấy phép
Dự án này được phân phối dưới giấy phép MIT.