from app import create_app
from app.models import db, Category, Product

app = create_app()
with app.app_context():
    # Create category
    category = Category(
        name='Hoa Quỳnh',
        description='Hoa quỳnh thơm ngát, tượng trưng cho sự thuần khiết và thanh cao'
    )
    db.session.add(category)
    db.session.flush()
    
    # Create product
    product = Product(
        name='Hoa Quỳnh Trắng',
        description='Bó hoa quỳnh trắng tinh khôi, tỏa hương thơm dịu nhẹ',
        price=350000,
        stock_quantity=20,
        category_id=category.id,
        image_url='static/images/uploads/hoaquynh.jpg'
    )
    db.session.add(product)
    db.session.commit()
    
    print('Added Hoa Quỳnh successfully!')