from app import create_app
from app.models import db, Product

app = create_app()

with app.app_context():
    total_products = Product.query.count()
    print(f"Tổng số sản phẩm: {total_products}")
    
    products = Product.query.all()
    products_with_images = len([p for p in products if p.image_url])
    print(f"Sản phẩm có hình ảnh: {products_with_images}")
    
    print("\nDanh sách sản phẩm:")
    for i, product in enumerate(products[:10], 1):
        image_status = "✅ Có hình ảnh" if product.image_url else "❌ Không có hình ảnh"
        print(f"{i}. {product.name} - {image_status}")
        if product.image_url:
            print(f"   Đường dẫn: {product.image_url}")