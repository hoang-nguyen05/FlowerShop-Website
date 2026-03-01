from app import create_app
from app.models import db, Category, Product

app = create_app()
with app.app_context():
    # Get Hoa Quynh category
    category = Category.query.filter_by(name='Hoa Quỳnh').first()
    
    # Add Hoa Quynh Vang
    product = Product(
        name='Hoa Quỳnh Vàng',
        description='Bó hoa quỳnh vàng rực rỡ, tượng trưng cho sự sang trọng',
        price=400000,
        stock_quantity=15,
        category_id=category.id,
        image_url='static/images/uploads/hoaquynhvang.jpg'
    )
    db.session.add(product)
    db.session.commit()
    
    print('Added Hoa Quỳnh Vàng successfully!')