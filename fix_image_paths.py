from app import create_app
from app.models import db, Category, Product

def fix_image_paths():
    app = create_app()
    
    with app.app_context():
        # Cập nhật ảnh cho danh mục
        category_images = {
            'Hoa Hồng': 'static/images/uploads/hoahong.jpg',
            'Hoa Cúc': 'static/images/uploads/hoacuc.jpg', 
            'Hoa Lan': 'static/images/uploads/hoalan.jpg',
            'Hoa Ly': 'static/images/uploads/hoaly.jpg',
            'Hoa Hướng Dương': 'static/images/uploads/sunflower.jpg'  # hoặc unnamed_1768784100.jpg
        }
        
        # Cập nhật ảnh cho sản phẩm
        product_images = {
            'Hoa Hồng Đỏ': 'static/images/uploads/red_roses.jpg',
            'Hoa Hồng Trắng': 'static/images/uploads/white_roses.jpg',
            'Hoa Cúc Đại Đóa': 'static/images/uploads/chrysanthemum.jpg',
            'Lan Hồ Điệp Tím': 'static/images/uploads/orchid.jpg',
            'Hoa Ly Trắng': 'static/images/uploads/lily.jpg',
            'Hướng Dương Nhỏ': 'static/images/uploads/unnamed_1768784100.jpg'
        }
        
        # Cập nhật danh mục
        for category_name, image_path in category_images.items():
            category = Category.query.filter_by(name=category_name).first()
            if category:
                category.image_url = image_path
                print(f"Updated category '{category_name}' with image: {image_path}")
        
        # Cập nhật sản phẩm
        for product_name, image_path in product_images.items():
            product = Product.query.filter_by(name=product_name).first()
            if product:
                product.image_url = image_path
                print(f"Updated product '{product_name}' with image: {image_path}")
        
        # Commit changes
        db.session.commit()
        print("All image paths updated successfully!")

if __name__ == '__main__':
    fix_image_paths()