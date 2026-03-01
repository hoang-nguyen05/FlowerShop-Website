from app import create_app
from app.models import db, Category
import os
import requests
from datetime import datetime

app = create_app()

# Danh sách hình ảnh mẫu cho từng danh mục
category_images = {
    "Hoa Hồng": "roses_category.jpg",
    "Hoa Cúc": "chrysanthemum_category.jpg", 
    "Hoa Lan": "orchid_category.jpg",
    "Hoa Ly": "lily_category.jpg",
    "Hoa Hướng Dương": "sunflower_category.jpg"
}

def download_category_image(keyword, save_path):
    """Tải hình ảnh danh mục mẫu"""
    try:
        # Dùng placeholder image service
        urls = {
            "roses_category.jpg": "https://picsum.photos/seed/roses_cat/300/200",
            "chrysanthemum_category.jpg": "https://picsum.photos/seed/chrys_cat/300/200", 
            "orchid_category.jpg": "https://picsum.photos/seed/orchid_cat/300/200",
            "lily_category.jpg": "https://picsum.photos/seed/lily_cat/300/200",
            "sunflower_category.jpg": "https://picsum.photos/seed/sunflower_cat/300/200"
        }
        
        url = urls.get(keyword, f"https://picsum.photos/seed/{keyword.replace('.jpg','')}/300/200")
        
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(response.content)
            print(f"✓ Đã tải hình ảnh danh mục: {keyword}")
            return True
    except Exception as e:
        print(f"✗ Lỗi khi tải {keyword}: {e}")
    
    return False

with app.app_context():
    categories = Category.query.all()
    timestamp = str(int(datetime.now().timestamp()))
    
    # Tạo thư mục uploads nếu chưa tồn tại
    upload_dir = os.path.join('app', 'static', 'images', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    
    print("Bắt đầu thêm hình ảnh cho danh mục...")
    
    for category in categories:
        if category.name in category_images:
            image_filename = category_images[category.name]
            image_path = os.path.join(upload_dir, image_filename)
            
            # Nếu file chưa tồn tại, tải về
            if not os.path.exists(image_path):
                if download_category_image(image_filename, image_path):
                    # Cập nhật đường dẫn trong database
                    category.image_url = f"static/images/uploads/{image_filename}"
                    print(f"✓ Đã gán hình ảnh cho danh mục: {category.name}")
                else:
                    print(f"⚠ Dùng placeholder cho danh mục: {category.name}")
            else:
                # File đã tồn tại
                category.image_url = f"static/images/uploads/{image_filename}"
                print(f"✓ Sử dụng hình ảnh có sẵn cho danh mục: {category.name}")
    
    # Lưu thay đổi vào database
    try:
        db.session.commit()
        print("\n🎉 Hoàn tất! Đã cập nhật hình ảnh cho tất cả danh mục.")
        print("💡 Bây giờ bạn có thể truy cập trang danh mục để thấy hình ảnh.")
    except Exception as e:
        print(f"\n❌ Lỗi khi lưu vào database: {e}")
        db.session.rollback()