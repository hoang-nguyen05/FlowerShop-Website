from app import create_app
from app.models import db, Product
import os
import requests
from datetime import datetime

app = create_app()

# Danh sách các URL ảnh mẫu để tải về
sample_images = {
    "Hoa Hồng Đỏ": "https://picsum.photos/seed/red_roses_{timestamp}/600/400.jpg",
    "Hoa Hồng Trắng": "https://picsum.photos/seed/white_roses_{timestamp}/600/400.jpg", 
    "Hoa Cúc Đại Đóa": "https://picsum.photos/seed/chrysanthemum_{timestamp}/600/400.jpg",
    "Lan Hồ Điệp Tím": "https://picsum.photos/seed/orchid_{timestamp}/600/400.jpg",
    "Hoa Ly Trắng": "https://picsum.photos/seed/lily_{timestamp}/600/400.jpg",
    "Hướng Dương Nhỏ": "https://picsum.photos/seed/sunflower_{timestamp}/600/400.jpg"
}

def download_image(url, filepath):
    """Tải ảnh từ URL và lưu vào file"""
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(response.content)
            return True
    except Exception as e:
        print(f"Lỗi khi tải ảnh: {e}")
    return False

with app.app_context():
    # Lấy tất cả sản phẩm
    products = Product.query.all()
    timestamp = str(int(datetime.now().timestamp()))
    
    # Tạo thư mục uploads nếu chưa tồn tại
    upload_dir = os.path.join('app', 'static', 'images', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    
    print("Bắt đầu thêm ảnh cho sản phẩm...")
    
    for product in products:
        if product.name in sample_images:
            # Tạo tên file ảnh dựa trên tên sản phẩm và timestamp
            safe_name = "".join(c for c in product.name if c.isalnum() or c in (' ', '-', '_')).rstrip()
            image_filename = f"{safe_name}_{timestamp}.jpg".replace(' ', '_')
            image_path = os.path.join(upload_dir, image_filename)
            
            # Tạo URL ảnh với timestamp duy nhất
            image_url = sample_images[product.name].format(timestamp=timestamp)
            
            # Tải ảnh về
            if download_image(image_url, image_path):
                # Cập nhật đường dẫn ảnh trong database
                product.image_url = f"static/images/uploads/{image_filename}"
                print(f"✓ Đã thêm ảnh cho: {product.name}")
            else:
                print(f"✗ Không thể tải ảnh cho: {product.name}")
    
    # Lưu thay đổi vào database
    try:
        db.session.commit()
        print("\n🎉 Hoàn tất! Đã thêm ảnh cho các sản phẩm.")
        print("💡 Bây giờ bạn có thể truy cập website để xem sản phẩm có ảnh.")
    except Exception as e:
        print(f"\n❌ Lỗi khi lưu vào database: {e}")
        db.session.rollback()