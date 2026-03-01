from app import create_app
from app.models import db, User, Category, Product, Review
import os

def init_database():
    app = create_app()
    
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Check if admin user already exists
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(
                username='admin',
                email='admin@example.com',
                first_name='System',
                last_name='Administrator',
                is_admin=True
            )
            admin_user.set_password('admin123')
            db.session.add(admin_user)
            print("Created default admin user: admin / admin123")
        
        # Create sample categories
        categories_data = [
            {'name': 'Hoa Hồng', 'description': 'Các loại hoa hồng đỏ, trắng, vàng, hồng...'},
            {'name': 'Hoa Cúc', 'description': 'Hoa cúc đại đóa, cúc mallow, cúc họa mi...'},
            {'name': 'Hoa Lan', 'description': 'Phong lan, lan hồ điệp, lan vũ nữ...'},
            {'name': 'Hoa Ly', 'description': 'Hoa ly trắng, vàng, cam...'},
            {'name': 'Hoa Hướng Dương', 'description': 'Hoa hướng dương tươi sáng, rực rỡ...'}
        ]
        
        for cat_data in categories_data:
            existing_cat = Category.query.filter_by(name=cat_data['name']).first()
            if not existing_cat:
                category = Category(**cat_data)
                db.session.add(category)
        
        db.session.commit()
        
        # Get categories for product creation
        categories = Category.query.all()
        
        # Create sample products
        if len(categories) > 0:
            products_data = [
                {
                    'name': 'Hoa Hồng Đỏ',
                    'description': 'Bó hoa hồng đỏ 12 bông, tượng trưng cho tình yêu nồng nàn và sâu sắc.',
                    'price': 350000,
                    'stock_quantity': 50,
                    'category_id': categories[0].id,
                    'discount_percent': 10
                },
                {
                    'name': 'Hoa Hồng Trắng',
                    'description': 'Bó hoa hồng trắng 10 bông, biểu tượng của sự thuần khiết và trong sáng.',
                    'price': 300000,
                    'stock_quantity': 30,
                    'category_id': categories[0].id,
                    'discount_percent': 5
                },
                {
                    'name': 'Hoa Cúc Đại Đóa',
                    'description': 'Bó hoa cúc đại đóa 20 bông, mang lại vẻ đẹp sang trọng và tinh tế.',
                    'price': 250000,
                    'stock_quantity': 40,
                    'category_id': categories[1].id,
                    'discount_percent': 0
                },
                {
                    'name': 'Lan Hồ Điệp Tím',
                    'description': 'Chậu lan hồ điệp tím cao cấp, phù hợp làm quà tặng hoặc trang trí nội thất.',
                    'price': 650000,
                    'stock_quantity': 15,
                    'category_id': categories[2].id,
                    'discount_percent': 15
                },
                {
                    'name': 'Hoa Ly Trắng',
                    'description': 'Bó hoa ly trắng 5 bông, thể hiện sự thanh cao và thuần khiết.',
                    'price': 400000,
                    'stock_quantity': 25,
                    'category_id': categories[3].id,
                    'discount_percent': 0
                },
                {
                    'name': 'Hướng Dương Nhỏ',
                    'description': 'Bó hoa hướng dương nhỏ 5 bông, mang lại năng lượng tích cực và sự vui vẻ.',
                    'price': 200000,
                    'stock_quantity': 35,
                    'category_id': categories[4].id,
                    'discount_percent': 12
                }
            ]
            
            for prod_data in products_data:
                existing_prod = Product.query.filter_by(name=prod_data['name']).first()
                if not existing_prod:
                    product = Product(**prod_data)
                    db.session.add(product)
        
        db.session.commit()
        print("Database initialized successfully!")
        print(f"- {User.query.count()} users")
        print(f"- {Category.query.count()} categories")
        print(f"- {Product.query.count()} products")

if __name__ == '__main__':
    init_database()