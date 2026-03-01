from app import create_app
from app.models import db, Product

app = create_app()

def update_product_image(product_id, new_image_filename):
    """
    Hàm cập nhật ảnh sản phẩm thủ công
    """
    with app.app_context():
        # Lấy sản phẩm theo ID
        product = Product.query.get(product_id)
        
        if product:
            old_image = product.image_url
            # Cập nhật đường dẫn ảnh mới
            product.image_url = f"static/images/uploads/{new_image_filename}"
            
            # Lưu thay đổi vào database
            db.session.commit()
            
            print(f"✅ Thành công!")
            print(f"- Sản phẩm: {product.name}")
            print(f"- Ảnh cũ: {old_image}")
            print(f"- Ảnh mới: {product.image_url}")
        else:
            print(f"❌ Không tìm thấy sản phẩm có ID = {product_id}")

# VÍ DỤ SỬ DỤNG:
# Thay ảnh sản phẩm có ID=1 bằng file "hoa_hong_moi.jpg"
# update_product_image(1, "hoa_hong_moi.jpg")

# In danh sách sản phẩm hiện tại
def list_products():
    with app.app_context():
        products = Product.query.all()
        print("DANH SÁCH SẢN PHẨM:")
        for product in products:
            status = "CÓ ẢNH" if product.image_url else "CHƯA CÓ ẢNH"
            print(f"ID {product.id}: {product.name} - {status}")
            if product.image_url:
                print(f"     Ảnh hiện tại: {product.image_url}")
        print(f"Tổng cộng: {len(products)} sản phẩm")

if __name__ == "__main__":
    print("=== CẬP NHẬT ẢNH SẢN PHẨM THỦ CÔNG ===\n")
    list_products()
    
    print("\n=== HƯỚNG DẪN ===")
    print("Để cập nhật ảnh, hãy gọi hàm: update_product_image(ID_SẢN_PHẨM, 'tên_file_ảnh.jpg')")
    print("Ví dụ: update_product_image(1, 'hoa_hong_moi.jpg')")