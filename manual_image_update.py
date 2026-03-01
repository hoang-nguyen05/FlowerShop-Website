from app import create_app
from app.models import db, Product
import os

app = create_app()

def manual_image_update():
    """
    Huong dan thay doi anh san pham thu cong:
    1. Copy file anh vao thu muc: C:/code/FlowerShopWebsite/app/static/images/uploads/
    2. Chay script nay de cap nhat duong dan anh trong database
    """
    
    with app.app_context():
        print("=== HUONG DAN THAY ANH SAN PHAM THU CONG ===\n")
        
        # Hien thi danh sach san pham hien tai
        products = Product.query.all()
        print("DANH SACH SAN PHAM:")
        for i, product in enumerate(products, 1):
            image_status = "CO ANH" if product.image_url else "CHUA CO ANH"
            print(f"{i}. ID: {product.id} - {product.name} [{image_status}]")
        
        print(f"\nTONG CONG: {len(products)} san pham")
        
        print("\n=== CAC BUOC THUC HIEN THU CONG ===")
        print("1. Copy file anh ban muon dung vao thu muc:")
        print("   C:/code/FlowerShopWebsite/app/static/images/uploads/")
        print("2. Dat ten file anh de nhan biet, vi du: hoa_hong_do_moi.jpg")
        print("3. Ghi chu lai ten file anh ban da copy")
        print("4. Nhap thong tin theo huong dan duoi day:\n")
        
        try:
            # Nhan thong tin tu nguoi dung
            product_id = input("Nhap ID san pham can thay anh (vi du: 1): ")
            new_image_filename = input("Nhap ten file anh moi (vi du: hoa_hong_do_moi.jpg): ")
            
            # Validate inputs
            product_id = int(product_id)
            product = Product.query.get(product_id)
            
            if not product:
                print(f"LOI: Khong tim thay san pham co ID = {product_id}")
                return
            
            # Kiem tra file anh co ton tai khong
            image_path = os.path.join('app', 'static', 'images', 'uploads', new_image_filename)
            if not os.path.exists(image_path):
                print(f"LOI: Khong tim thay file anh {image_path}")
                print("Vui long kiem tra lai ten file va dam bao file da duoc copy vao thu muc uploads")
                return
            
            # Cap nhat duong dan anh trong database
            old_image = product.image_url
            product.image_url = f"static/images/uploads/{new_image_filename}"
            
            # Luu thay doi
            db.session.commit()
            
            print(f"\nTHANH CONG!")
            print(f"- San pham: {product.name}")
            print(f"- Anh cu: {old_image}")
            print(f"- Anh moi: {product.image_url}")
            print(f"- Duong dan file: {image_path}")
            
        except ValueError:
            print("LOI: Vui long nhap ID san pham la mot so nguyen")
        except Exception as e:
            print(f"LOI: {str(e)}")
            db.session.rollback()

def bulk_manual_update():
    """
    Cap nhat nhieu san pham cung luc
    """
    with app.app_context():
        print("\n=== CAP NHAT NHIEU SAN PHAM CUNG LUC ===")
        
        # Danh sach cap nhat mau (sua doi theo nhu cau cua ban)
        updates = [
            {"product_id": 1, "image_filename": "hoa_hong_do_moi.jpg"},
            {"product_id": 2, "image_filename": "hoa_hong_trang_moi.jpg"},
            {"product_id": 3, "image_filename": "hoa_cuc_moi.jpg"},
        ]
        
        print("Duoi day la mau danh sach cap nhat. Ban co the sua trong code:")
        for update in updates:
            print(f"  San pham ID {update['product_id']} -> {update['image_filename']}")
        
        print("\nDE THUC HIEN:")
        print("1. Copy cac file anh vao thu muc uploads")
        print("2. Sua danh sach updates o tren theo nhu cau")
        print("3. Chay lai script nay voi ham nay")

if __name__ == "__main__":
    print("Chon che do:")
    print("1. Cap nhat tung san pham")
    print("2. Xem huong dan chung")
    
    choice = input("Nhap lua chon (1 hoac 2): ")
    
    if choice == "1":
        manual_image_update()
    elif choice == "2":
        manual_image_update()  # Just show the instructions
    else:
        print("Lua chon khong hop le")