from app import create_app
from app.models import db, Category
import os

app = create_app()

print("=== UPDATE ẢNH CHO DANH MỤC HOA ===")

with app.app_context():
    # Lấy tất cả danh mục
    categories = Category.query.all()
    
    print("Danh sách danh mục hiện tại:")
    for i, category in enumerate(categories, 1):
        print(f"{i}. {category.name}")
    
    print("\n--- Bắt đầu cập nhật ảnh ---")
    
    # Tạo ánh xạ tên danh mục với tên file ảnh
    category_images = {
        'Hoa Hồng': 'hoahong.jpg',
        'Hoa Cúc': 'hoacuc.jpg', 
        'Hoa Lan': 'hoalan.jpg',
        'Hoa Ly': 'hoaly.jpg',
        'Hoa Hướng Dương': 'unnamed_1768784100.jpg'
    }
    
    for category in categories:
        if category.name in category_images:
            image_filename = category_images[category.name]
            image_path = f"static/images/uploads/{image_filename}"
            
            # Kiểm tra xem file có tồn tại không
            full_path = os.path.join('app', image_path)
            if os.path.exists(full_path):
                category.image_url = image_path
                print(f"✓ Cập nhật ảnh cho danh mục '{category.name}': {image_path}")
            else:
                print(f"✗ File không tồn tại: {full_path}")
        else:
            print(f"? Không có ảnh tương ứng cho danh mục: {category.name}")
    
    # Lưu thay đổi vào database
    try:
        db.session.commit()
        print("\n🎉 Cập nhật ảnh cho danh mục thành công!")
    except Exception as e:
        db.session.rollback()
        print(f"\n❌ Lỗi khi cập nhật: {str(e)}")

print("\n💡 Sau khi cập nhật, bạn cần refresh lại trang web để thấy thay đổi.")