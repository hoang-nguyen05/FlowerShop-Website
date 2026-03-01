from app import create_app
from app.models import db, Product
import os

app = create_app()

with app.app_context():
    products = Product.query.all()
    print('=== KIỂM TRA FILE ẢNH SẢN PHẨM ===')
    for product in products:
        if product.image_url:
            file_path = os.path.join('app', product.image_url)
            exists = os.path.exists(file_path)
            print(f'{product.name}: {product.image_url} - {"TỒN TẠI" if exists else "KHÔNG TỒN TẠI"}')
        else:
            print(f'{product.name}: Không có ảnh')
    
    print('\n=== KIỂM TRA FILE ẢNH DANH MỤC ===')
    from app.models import Category
    categories = Category.query.all()
    for category in categories:
        if category.image_url:
            file_path = os.path.join('app', category.image_url)
            exists = os.path.exists(file_path)
            print(f'{category.name}: {category.image_url} - {"TỒN TẠI" if exists else "KHÔNG TỒN TẠI"}')
        else:
            print(f'{category.name}: Không có ảnh')