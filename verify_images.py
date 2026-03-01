from app import create_app
from app.models import db, Category, Product

def verify_image_paths():
    app = create_app()
    
    with app.app_context():
        print("=== Categories ===")
        categories = Category.query.all()
        for category in categories:
            print(f"Category: {category.name}")
            print(f"  Image URL: {category.image_url}")
            print()
        
        print("=== Products ===")
        products = Product.query.all()
        for product in products:
            print(f"Product: {product.name}")
            print(f"  Image URL: {product.image_url}")
            print()

if __name__ == '__main__':
    verify_image_paths()