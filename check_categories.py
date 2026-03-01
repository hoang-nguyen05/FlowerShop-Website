from app import create_app
from app.models import db, Category

app = create_app()

with app.app_context():
    categories = Category.query.all()
    print(f"Tổng số danh mục: {len(categories)}")
    
    categories_with_images = len([c for c in categories if c.image_url])
    print(f"Danh mục có hình ảnh: {categories_with_images}")
    
    print("\nDanh sách danh mục:")
    for i, category in enumerate(categories, 1):
        image_status = "✅ Có hình ảnh" if category.image_url else "❌ Không có hình ảnh"
        print(f"{i}. {category.name} - {image_status}")
        if category.image_url:
            print(f"   Đường dẫn: {category.image_url}")