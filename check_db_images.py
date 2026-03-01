from app import create_app
from app.models import Product, Category

app = create_app()

with app.app_context():
    print('=== KIỂM TRA DATABASE ===')
    products = Product.query.all()
    print('Sản phẩm trong database:')
    for p in products:
        print(f'  {p.name}: {p.image_url}')
    
    print()
    categories = Category.query.all()
    print('Danh mục trong database:')
    for c in categories:
        print(f'  {c.name}: {c.image_url}')