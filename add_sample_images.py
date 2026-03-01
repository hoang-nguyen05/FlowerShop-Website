from app import create_app
from app.models import db, Product
import os
import shutil

app = create_app()

# Danh sách hình ảnh mẫu cho từng sản phẩm
sample_images = {
    "Hoa Hồng Đỏ": "red_roses.jpg",
    "Hoa Hồng Trắng": "white_roses.jpg", 
    "Hoa Cúc Đại Đóa": "chrysanthemum.jpg",
    "Lan Hồ Điệp Tím": "orchid.jpg",
    "Hoa Ly Trắng": "lily.jpg",
    "Hướng Dương Nhỏ": "sunflower.jpg"
}

def download_sample_image(keyword, save_path):
    """Tải hình ảnh mẫu từ Unsplash"""
    import requests
    
    # URL tìm kiếm Unsplash với từ khóa tiếng Việt
    search_terms = {
        "red_roses.jpg": "red roses bouquet",
        "white_roses.jpg": "white roses flowers",
        "chrysanthemum.jpg": "chrysanthemum flowers",
        "orchid.jpg": "purple orchid flower",
        "lily.jpg": "white lily flowers",
        "sunflower.jpg": "sunflower bouquet"
    }
    
    term = search_terms.get(keyword, keyword.replace(".jpg", ""))
    
    try:
        # Dùng placeholder image service thay vì Unsplash API
        urls = {
            "red_roses.jpg": "https://picsum.photos/seed/roses1/600/400",
            "white_roses.jpg": "https://picsum.photos/seed/roses2/600/400", 
            "chrysanthemum.jpg": "https://picsum.photos/seed/chrys/600/400",
            "orchid.jpg": "https://picsum.photos/seed/orchid/600/400",
            "lily.jpg": "https://picsum.photos/seed/lily/600/400",
            "sunflower.jpg": "https://picsum.photos/seed/sunflower/600/400"
        }
        
        url = urls.get(keyword, f"https://picsum.photos/seed/{keyword.replace('.jpg','')}/600/400")
        
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            with open(save_path, 'wb') as f:
                f.write(response.content)
            print(f"✓ Đã tải hình ảnh: {keyword}")
            return True
    except Exception as e:
        print(f"✗ Lỗi khi tải {keyword}: {e}")
    
    return False

with app.app_context():
    products = Product.query.all()
    
    # Tạo thư mục uploads nếu chưa tồn tại
    upload_dir = os.path.join('app', 'static', 'images', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    
    print("Bắt đầu thêm hình ảnh cho sản phẩm...")
    
    for product in products:
        if product.name in sample_images:
            image_filename = sample_images[product.name]
            image_path = os.path.join(upload_dir, image_filename)
            
            # Nếu file chưa tồn tại, tải về
            if not os.path.exists(image_path):
                if download_sample_image(image_filename, image_path):
                    # Cập nhật đường dẫn trong database
                    product.image_url = f"static/images/uploads/{image_filename}"
                    print(f"✓ Đã gán hình ảnh cho: {product.name}")
                else:
                    # Dùng placeholder nếu không tải được
                    product.image_url = None
                    print(f"⚠ Dùng placeholder cho: {product.name}")
            else:
                # File đã tồn tại
                product.image_url = f"static/images/uploads/{image_filename}"
                print(f"✓ Sử dụng hình ảnh có sẵn cho: {product.name}")
    
    # Lưu thay đổi vào database
    try:
        db.session.commit()
        print("\n🎉 Hoàn tất! Đã cập nhật hình ảnh cho tất cả sản phẩm.")
        print("💡 Bây giờ bạn có thể refresh website để thấy hình ảnh.")
    except Exception as e:
        print(f"\n❌ Lỗi khi lưu vào database: {e}")
        db.session.rollback()