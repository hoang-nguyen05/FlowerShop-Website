from app import create_app
from app.models import db, Category, Product
import os

def update_image_paths():
    app = create_app()
    
    with app.app_context():
        # Define mapping between category/product names and image filenames
        category_images = {
            'Hoa Hồng': 'static/images/uploads/roses_category.jpg',
            'Hoa Cúc': 'static/images/uploads/chrysanthemum_category.jpg',
            'Hoa Lan': 'static/images/uploads/orchid_category.jpg',
            'Hoa Ly': 'static/images/uploads/lily_category.jpg',
            'Hoa Hướng Dương': 'static/images/uploads/sunflower_category.jpg'
        }
        
        # Updated product images to match actual files in uploads folder
        product_images = {
            'Hoa Hồng Đỏ': 'static/images/uploads/red_roses.jpg',
            'Hoa Hồng Trắng': 'static/images/uploads/Hoa_Hồng_Trắng_1768759570.jpg',
            'Hoa Cúc Đại Đóa': 'static/images/uploads/Hoa_Cúc_Đại_Đóa_1768759570.jpg',
            'Lan Hồ Điệp Tím': 'static/images/uploads/Lan_Hồ_Điệp_Tím_1768759570.jpg',
            'Hoa Ly Trắng': 'static/images/uploads/Hoa_Ly_Trắng_1768759570.jpg',
            'Hướng Dương Nhỏ': 'static/images/uploads/Hướng_Dương_Nhỏ_1768759570.jpg'
        }
        
        # Update category images
        for category_name, image_path in category_images.items():
            category = Category.query.filter_by(name=category_name).first()
            if category:
                category.image_url = image_path
                print(f"Updated category '{category_name}' with image: {image_path}")
        
        # Update product images
        for product_name, image_path in product_images.items():
            product = Product.query.filter_by(name=product_name).first()
            if product:
                product.image_url = image_path
                print(f"Updated product '{product_name}' with image: {image_path}")
        
        # Commit all changes
        db.session.commit()
        print("All image paths updated successfully!")

if __name__ == '__main__':
    update_image_paths()