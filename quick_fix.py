from app import create_app
from app.models import db, Category, Product

app = create_app()
with app.app_context():
    # Update categories
    Category.query.filter_by(name='Hoa Hồng').update({'image_url': 'static/images/uploads/hoahong.jpg'})
    Category.query.filter_by(name='Hoa Cúc').update({'image_url': 'static/images/uploads/hoacuc.jpg'})
    Category.query.filter_by(name='Hoa Lan').update({'image_url': 'static/images/uploads/hoalan.jpg'})
    Category.query.filter_by(name='Hoa Ly').update({'image_url': 'static/images/uploads/hoaly.jpg'})
    
    # Update products
    Product.query.filter_by(name='Hướng Dương Nhỏ').update({'image_url': 'static/images/uploads/unnamed_1768784100.jpg'})
    Product.query.filter_by(name='Hoa Ly Trắng').update({'image_url': 'static/images/uploads/lily.jpg'})
    Product.query.filter_by(name='Lan Hồ Điệp Tím').update({'image_url': 'static/images/uploads/orchid.jpg'})
    Product.query.filter_by(name='Hoa Cúc Đại Đóa').update({'image_url': 'static/images/uploads/chrysanthemum.jpg'})
    Product.query.filter_by(name='Hoa Hồng Trắng').update({'image_url': 'static/images/uploads/white_roses.jpg'})
    Product.query.filter_by(name='Hoa Hồng Đỏ').update({'image_url': 'static/images/uploads/red_roses.jpg'})
    
    db.session.commit()
    print('Image paths updated successfully!')