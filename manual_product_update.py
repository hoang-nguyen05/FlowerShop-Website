from app import create_app
from app.models import db, Product
import os

app = create_app()

print("=== UPDATE ẢNH CHO SẢN PHẨM ===")

with app.app_context():
    # Lấy tất cả sản phẩm
    products = Product.query.all()
    
    print("Danh sách sản phẩm hiện tại:")
    for i, product in enumerate(products, 1):
        print(f"{i}. {product.name}")
    
    print("\n--- Bắt đầu cập nhật ảnh ---")
    
    # Tạo ánh xạ tên sản phẩm với tên file ảnh
    product_images = {
        'Hoa Hồng Đỏ': 'hoahong.jpg',
        'Hoa Hồng Trắng': 'unnamed_1768784100.jpg',
        'Hoa Cúc Đại Đóa': 'hoacuc.jpg',
        'Lan Hồ Điệp Tím': 'hoalan.jpg',
        'Hoa Ly Trắng': 'hoaly.jpg',
        'Hướng Dương Nhỏ': 'unnamed_1768784100.jpg'
    }
    
    for product in products:
        if product.name in product_images:
            image_filename = product_images[product.name]
            image_path = f"static/images/uploads/{image_filename}"
            
            # Kiểm tra xem file có tồn tại không
            full_path = os.path.join('app', image_path)
            if os.path.exists(full_path):
                product.image_url = image_path
                print(f"✓ Cập nhật ảnh cho sản phẩm '{product.name}': {image_path}")
            else:
                print(f"✗ File không tồn tại: {full_path}")
        else:
            print(f"? Không có ảnh tương ứng cho sản phẩm: {product.name}")
    
    # Lưu thay đổi vào database
    try:
        db.session.commit()
        print("\n🎉 Cập nhật ảnh cho sản phẩm thành công!")
    except Exception as e:
        db.session.rollback()
        print(f"\n❌ Lỗi khi cập nhật: {str(e)}")

print("\n💡 Sau khi cập nhật, bạn cần refresh lại trang web để thấy thay đổi.")