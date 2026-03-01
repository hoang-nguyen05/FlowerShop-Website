from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, jsonify, current_app, Response
from flask_login import login_required, current_user
from .models import Product, Category, Review, AuditTrail, User
from . import db
import os
import csv
import json
import io
from werkzeug.utils import secure_filename
from datetime import datetime
from sqlalchemy import or_, and_

bp = Blueprint('products', __name__)

def log_audit_action(table_name, record_id, action, old_values=None, new_values=None, user_id=None):
    """Log an audit trail entry for data changes"""
    try:
        audit_entry = AuditTrail(
            table_name=table_name,
            record_id=record_id,
            action=action,
            old_values=json.dumps(old_values) if old_values else None,
            new_values=json.dumps(new_values) if new_values else None,
            changed_by=user_id,
            ip_address=request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR'))
        )
        db.session.add(audit_entry)
        db.session.commit()
    except Exception as e:
        # Don't let audit logging break the main functionality
        current_app.logger.error(f"Audit logging failed: {e}")
        db.session.rollback()

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def validate_image_dimensions(file_stream):
    """Validate image dimensions to ensure minimum size"""
    try:
        from PIL import Image
        img = Image.open(file_stream)
        width, height = img.size
        
        # Minimum dimensions: 100x100 pixels
        min_width, min_height = 100, 100
        
        if width < min_width or height < min_height:
            return False, f"Kích thước hình ảnh quá nhỏ. Tối thiểu: {min_width}x{min_height}px, Hiện tại: {width}x{height}px"
        
        # Maximum dimensions: 5000x5000 pixels (to prevent oversized images)
        max_width, max_height = 5000, 5000
        if width > max_width or height > max_height:
            return False, f"Kích thước hình ảnh quá lớn. Tối đa: {max_width}x{max_height}px, Hiện tại: {width}x{height}px"
        
        return True, "OK"
    except Exception as e:
        return False, f"Lỗi khi kiểm tra kích thước hình ảnh: {str(e)}"

@bp.route('/products')
def list_products():
    page = request.args.get('page', 1, type=int)
    category_id = request.args.get('category', type=int)
    sort_by = request.args.get('sort', 'newest')  # newest, oldest, price_low, price_high, name_asc, name_desc, rating, popularity
    search_query = request.args.get('q', '').strip()
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    in_stock = request.args.get('in_stock', type=bool)
    on_sale = request.args.get('on_sale', type=bool)
    featured = request.args.get('featured', type=bool)
    
    products_query = Product.query.filter_by(is_active=True)
    
    # Apply search filter
    if search_query:
        products_query = products_query.filter(
            or_(
                Product.name.contains(search_query),
                Product.description.contains(search_query),
                Product.sku.contains(search_query)
            )
        )
    
    # Apply category filter
    if category_id:
        products_query = products_query.filter_by(category_id=category_id)
    
    # Apply price range filter
    if min_price is not None:
        products_query = products_query.filter(Product.price >= min_price)
    if max_price is not None:
        products_query = products_query.filter(Product.price <= max_price)
    
    # Apply stock filter
    if in_stock:
        products_query = products_query.filter(Product.stock_quantity > 0)
    
    # Apply discount filter
    if on_sale:
        products_query = products_query.filter(Product.discount_percent > 0)
    
    # Apply featured filter
    if featured:
        products_query = products_query.filter(Product.featured == True)
    
    # Apply sorting
    if sort_by == 'newest':
        products_query = products_query.order_by(Product.created_at.desc())
    elif sort_by == 'oldest':
        products_query = products_query.order_by(Product.created_at.asc())
    elif sort_by == 'price_low':
        products_query = products_query.order_by(Product.price.asc())
    elif sort_by == 'price_high':
        products_query = products_query.order_by(Product.price.desc())
    elif sort_by == 'name_asc':
        products_query = products_query.order_by(Product.name.asc())
    elif sort_by == 'name_desc':
        products_query = products_query.order_by(Product.name.desc())
    elif sort_by == 'rating':
        # Order by average rating (this is a simplified version)
        products_query = products_query.outerjoin(Review).group_by(Product.id).order_by(
            db.func.avg(Review.rating).desc().nullslast()
        )
    elif sort_by == 'popularity':
        # Order by number of reviews (popularity proxy)
        products_query = products_query.outerjoin(Review).group_by(Product.id).order_by(
            db.func.count(Review.id).desc()
        )
    
    # Pagination
    products = products_query.paginate(page=page, per_page=12, error_out=False)
    
    categories = Category.query.filter_by(is_active=True).all()
    
    # Get filter statistics
    total_products = Product.query.filter_by(is_active=True).count()
    in_stock_count = Product.query.filter_by(is_active=True).filter(Product.stock_quantity > 0).count()
    on_sale_count = Product.query.filter_by(is_active=True).filter(Product.discount_percent > 0).count()
    featured_count = Product.query.filter_by(is_active=True, featured=True).count()
    
    return render_template('products/list.html', 
                         products=products.items, 
                         pagination=products,
                         categories=categories,
                         selected_category=category_id,
                         sort_by=sort_by,
                         search_query=search_query,
                         min_price=min_price,
                         max_price=max_price,
                         in_stock=in_stock,
                         on_sale=on_sale,
                         featured=featured,
                         total_products=total_products,
                         in_stock_count=in_stock_count,
                         on_sale_count=on_sale_count,
                         featured_count=featured_count)

@bp.route('/product/<int:id>')
def detail(id):
    product = Product.query.filter_by(id=id, is_active=True).first_or_404()
    reviews = Review.query.filter_by(product_id=id, is_approved=True).all()
    
    # Calculate average rating
    avg_rating = 0
    if reviews:
        total_rating = sum(review.rating for review in reviews)
        avg_rating = total_rating / len(reviews)
    
    # Get related products (same category, excluding current product)
    related_products = Product.query.filter(
        Product.category_id == product.category_id,
        Product.id != product.id,
        Product.is_active == True
    ).limit(4).all()
    
    return render_template('products/detail.html', 
                         product=product, 
                         reviews=reviews, 
                         avg_rating=avg_rating,
                         related_products=related_products)

@bp.route('/product/create', methods=['GET', 'POST'])
@login_required
def create_product():
    if not current_user.is_admin:
        flash('Bạn không có quyền tạo sản phẩm!', 'error')
        return redirect(url_for('main.index'))
    
    categories = Category.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        # Get form data
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price = request.form.get('price')
        stock_quantity = request.form.get('stock_quantity')
        category_id = request.form.get('category_id')
        discount_percent = request.form.get('discount_percent', 0)
        sku = request.form.get('sku', '').strip()
        # Handle empty SKU - set to None to avoid unique constraint violation
        if not sku:
            sku = None
        weight = request.form.get('weight')
        dimensions = request.form.get('dimensions', '').strip()
        seo_description = request.form.get('seo_description', '').strip()
        meta_keywords = request.form.get('meta_keywords', '').strip()
        featured = bool(request.form.get('featured'))
        
        # Validation
        errors = []
        
        if not name:
            errors.append('Tên sản phẩm không được để trống')
        elif len(name) < 3:
            errors.append('Tên sản phẩm phải có ít nhất 3 ký tự')
        elif Product.query.filter_by(name=name).first():
            errors.append('Tên sản phẩm đã tồn tại')
        
        if not description:
            errors.append('Mô tả không được để trống')
        elif len(description) < 10:
            errors.append('Mô tả phải có ít nhất 10 ký tự')
        
        try:
            price = float(price) if price else 0
            if price <= 0:
                errors.append('Giá phải lớn hơn 0')
        except ValueError:
            errors.append('Giá không hợp lệ')
        
        try:
            stock_quantity = int(stock_quantity) if stock_quantity else 0
            if stock_quantity < 0:
                errors.append('Số lượng tồn kho không được âm')
        except ValueError:
            errors.append('Số lượng tồn kho không hợp lệ')
        
        if not category_id:
            errors.append('Vui lòng chọn danh mục')
        elif not Category.query.get(category_id):
            errors.append('Danh mục không tồn tại')
        
        try:
            discount_percent = float(discount_percent) if discount_percent else 0
            if discount_percent < 0 or discount_percent > 100:
                errors.append('Phần trăm giảm giá phải từ 0 đến 100')
        except ValueError:
            errors.append('Phần trăm giảm giá không hợp lệ')
        
        if sku:  # Only validate if SKU is provided
            if Product.query.filter_by(sku=sku).first():
                errors.append('SKU đã tồn tại')
            elif len(sku) > 50:
                errors.append('SKU không được vượt quá 50 ký tự')
        
        if weight:
            try:
                weight = float(weight)
                if weight <= 0:
                    errors.append('Trọng lượng phải lớn hơn 0')
            except ValueError:
                errors.append('Trọng lượng không hợp lệ')
        
        # File validation
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    errors.append('Định dạng file không được hỗ trợ. Chỉ chấp nhận PNG, JPG, JPEG, GIF')
                else:
                    # Check file size (max 5MB)
                    file.seek(0, os.SEEK_END)
                    file_length = file.tell()
                    file.seek(0)
                    if file_length > 5 * 1024 * 1024:  # 5MB
                        errors.append('Kích thước file không được vượt quá 5MB')
                    else:
                        # Validate image dimensions
                        is_valid, msg = validate_image_dimensions(file.stream)
                        if not is_valid:
                            errors.append(msg)
                        else:
                            # Reset file pointer after reading dimensions
                            file.seek(0)
        
        # If validation fails, return errors
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('products/create.html', categories=categories)
        
        # Handle image upload
        if 'image' in request.files and request.files['image'].filename != '':
            file = request.files['image']
            filename = secure_filename(file.filename)
            # Add timestamp to avoid filename conflicts
            import time
            timestamp = str(int(time.time()))
            name_part, ext = os.path.splitext(filename)
            filename = f"{name_part}_{timestamp}{ext}"
            
            # Save file
            upload_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'app', 'static', 'images', 'uploads')
            os.makedirs(upload_path, exist_ok=True)
            file.save(os.path.join(upload_path, filename))
            image_url = f"static/images/uploads/{filename}"
        
        # Create new product
        product = Product(
            name=name,
            description=description,
            price=price,
            stock_quantity=stock_quantity,
            category_id=int(category_id),
            discount_percent=discount_percent,
            image_url=image_url,
            sku=sku,
            weight=weight,
            dimensions=dimensions,
            seo_description=seo_description,
            meta_keywords=meta_keywords,
            featured=featured,
            created_by=current_user.id,
            updated_by=current_user.id
        )
        
        try:
            db.session.add(product)
            db.session.flush()  # Get the product ID for audit log
            
            # Log audit trail
            new_values = {
                'name': name,
                'price': price,
                'stock_quantity': stock_quantity,
                'category_id': category_id,
                'discount_percent': discount_percent
            }
            log_audit_action('product', product.id, 'INSERT', new_values=new_values, user_id=current_user.id)
            
            db.session.commit()
            
            flash('Tạo sản phẩm thành công!', 'success')
            return redirect(url_for('products.detail', id=product.id))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Lỗi khi tạo sản phẩm: {str(e)}', 'error')
            # Clean up uploaded file if database operation failed
            if image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), image_url)):
                try:
                    os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), image_url))
                except:
                    pass
    
    return render_template('products/create.html', categories=categories)

@bp.route('/products/bulk-delete', methods=['POST'])
@login_required
def bulk_delete_products():
    """Bulk delete products with confirmation"""
    if not current_user.is_admin:
        return jsonify({'error': 'Không có quyền thực hiện thao tác này'}), 403
    
    product_ids = request.json.get('product_ids', [])
    if not product_ids:
        return jsonify({'error': 'Không có sản phẩm nào được chọn'}), 400
    
    try:
        # Get products to be deleted
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        if not products:
            return jsonify({'error': 'Không tìm thấy sản phẩm'}), 404
        
        deleted_count = 0
        errors = []
        
        for product in products:
            try:
                # Log audit trail before deletion
                old_values = {
                    'name': product.name,
                    'price': product.price,
                    'stock_quantity': product.stock_quantity
                }
                log_audit_action('product', product.id, 'DELETE', old_values=old_values, user_id=current_user.id)
                
                # Remove image file if exists
                if product.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url)):
                    try:
                        os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url))
                    except Exception as e:
                        current_app.logger.error(f"Failed to delete image {product.image_url}: {e}")
                
                db.session.delete(product)
                deleted_count += 1
            except Exception as e:
                errors.append(f'Lỗi khi xóa sản phẩm {product.name}: {str(e)}')
        
        db.session.commit()
        
        message = f'Đã xóa {deleted_count} sản phẩm thành công'
        if errors:
            message += f'. {len(errors)} lỗi xảy ra.'
        
        return jsonify({
            'success': True,
            'message': message,
            'deleted_count': deleted_count,
            'errors': errors
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Lỗi hệ thống: {str(e)}'}), 500

@bp.route('/products/bulk-edit', methods=['POST'])
@login_required
def bulk_edit_products():
    """Bulk edit products (change category, status, etc.)"""
    if not current_user.is_admin:
        return jsonify({'error': 'Không có quyền thực hiện thao tác này'}), 403
    
    data = request.json
    product_ids = data.get('product_ids', [])
    updates = data.get('updates', {})
    
    if not product_ids:
        return jsonify({'error': 'Không có sản phẩm nào được chọn'}), 400
    
    if not updates:
        return jsonify({'error': 'Không có thông tin cập nhật'}), 400
    
    try:
        products = Product.query.filter(Product.id.in_(product_ids)).all()
        if not products:
            return jsonify({'error': 'Không tìm thấy sản phẩm'}), 404
        
        updated_count = 0
        errors = []
        
        for product in products:
            try:
                old_values = {}
                new_values = {}
                
                # Track original values for audit
                if 'category_id' in updates:
                    old_values['category_id'] = product.category_id
                    product.category_id = int(updates['category_id'])
                    new_values['category_id'] = product.category_id
                
                if 'is_active' in updates:
                    old_values['is_active'] = product.is_active
                    product.is_active = bool(updates['is_active'])
                    new_values['is_active'] = product.is_active
                
                if 'featured' in updates:
                    old_values['featured'] = product.featured
                    product.featured = bool(updates['featured'])
                    new_values['featured'] = product.featured
                
                if 'discount_percent' in updates:
                    old_values['discount_percent'] = product.discount_percent
                    try:
                        product.discount_percent = float(updates['discount_percent'])
                        new_values['discount_percent'] = product.discount_percent
                    except ValueError:
                        errors.append(f'Giá trị giảm giá không hợp lệ cho sản phẩm {product.name}')
                        continue
                
                if old_values:  # Only log if changes were made
                    log_audit_action('product', product.id, 'UPDATE', old_values=old_values, new_values=new_values, user_id=current_user.id)
                    product.updated_by = current_user.id
                    product.updated_at = datetime.utcnow()
                    updated_count += 1
                    
            except Exception as e:
                errors.append(f'Lỗi khi cập nhật sản phẩm {product.name}: {str(e)}')
        
        db.session.commit()
        
        message = f'Đã cập nhật {updated_count} sản phẩm thành công'
        if errors:
            message += f'. {len(errors)} lỗi xảy ra.'
        
        return jsonify({
            'success': True,
            'message': message,
            'updated_count': updated_count,
            'errors': errors
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Lỗi hệ thống: {str(e)}'}), 500

@bp.route('/products/export', methods=['GET'])
@login_required
def export_products():
    """Export products to CSV"""
    if not current_user.is_admin:
        flash('Không có quyền thực hiện thao tác này', 'error')
        return redirect(url_for('products.list_products'))
    
    try:
        # Get all products
        products = Product.query.all()
        
        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'ID', 'Tên sản phẩm', 'Mô tả', 'Giá', 'Số lượng tồn', 'Danh mục', 
            'Giảm giá (%)', 'SKU', 'Trọng lượng (kg)', 'Kích thước', 'Đặc trưng',
            'Ngày tạo', 'Ngày cập nhật'
        ])
        
        # Write data
        for product in products:
            writer.writerow([
                product.id,
                product.name,
                product.description[:100] if product.description else '',
                product.price,
                product.stock_quantity,
                product.category_obj.name if product.category_obj else '',
                product.discount_percent,
                product.sku or '',
                product.weight or '',
                product.dimensions or '',
                'Có' if product.featured else 'Không',
                product.created_at.strftime('%Y-%m-%d %H:%M:%S') if product.created_at else '',
                product.updated_at.strftime('%Y-%m-%d %H:%M:%S') if product.updated_at else ''
            ])
        
        # Return CSV file
        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=products_export.csv'}
        )
        
    except Exception as e:
        flash(f'Lỗi khi xuất file: {str(e)}', 'error')
        return redirect(url_for('products.list_products'))

@bp.route('/products/import', methods=['POST'])
@login_required
def import_products():
    """Import products from CSV file"""
    if not current_user.is_admin:
        return jsonify({'error': 'Không có quyền thực hiện thao tác này'}), 403
    
    if 'file' not in request.files:
        return jsonify({'error': 'Vui lòng chọn file CSV'}), 400
    
    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'Vui lòng chọn file CSV'}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Chỉ chấp nhận file CSV'}), 400
    
    try:
        # Read CSV file
        stream = io.StringIO(file.stream.read().decode('utf-8'))
        csv_reader = csv.DictReader(stream)
        
        imported_count = 0
        errors = []
        required_fields = ['Tên sản phẩm', 'Giá', 'Số lượng tồn', 'Danh mục']
        
        for row_num, row in enumerate(csv_reader, start=2):
            try:
                # Validate required fields
                missing_fields = [field for field in required_fields if not row.get(field)]
                if missing_fields:
                    errors.append(f'Dòng {row_num}: Thiếu các trường bắt buộc: {", ".join(missing_fields)}')
                    continue
                
                # Validate category exists
                category_name = row['Danh mục']
                category = Category.query.filter_by(name=category_name).first()
                if not category:
                    errors.append(f'Dòng {row_num}: Danh mục "{category_name}" không tồn tại')
                    continue
                
                # Validate price
                try:
                    price = float(row['Giá'])
                    if price <= 0:
                        errors.append(f'Dòng {row_num}: Giá phải lớn hơn 0')
                        continue
                except ValueError:
                    errors.append(f'Dòng {row_num}: Giá không hợp lệ')
                    continue
                
                # Validate stock quantity
                try:
                    stock_quantity = int(row['Số lượng tồn'])
                    if stock_quantity < 0:
                        errors.append(f'Dòng {row_num}: Số lượng tồn kho không được âm')
                        continue
                except ValueError:
                    errors.append(f'Dòng {row_num}: Số lượng tồn kho không hợp lệ')
                    continue
                
                # Validate discount (if provided)
                discount_percent = 0
                if row.get('Giảm giá (%)'):
                    try:
                        discount_percent = float(row['Giảm giá (%)'])
                        if discount_percent < 0 or discount_percent > 100:
                            errors.append(f'Dòng {row_num}: Phần trăm giảm giá phải từ 0 đến 100')
                            continue
                    except ValueError:
                        errors.append(f'Dòng {row_num}: Phần trăm giảm giá không hợp lệ')
                        continue
                
                # Check if product with same name already exists
                if Product.query.filter_by(name=row['Tên sản phẩm']).first():
                    errors.append(f'Dòng {row_num}: Sản phẩm "{row["Tên sản phẩm"]}" đã tồn tại')
                    continue
                
                # Create product
                product = Product(
                    name=row['Tên sản phẩm'],
                    description=row.get('Mô tả', ''),
                    price=price,
                    stock_quantity=stock_quantity,
                    category_id=category.id,
                    discount_percent=discount_percent,
                    sku=row.get('SKU', ''),
                    weight=float(row['Trọng lượng (kg)']) if row.get('Trọng lượng (kg)') else None,
                    dimensions=row.get('Kích thước', ''),
                    featured=row.get('Đặc trưng') == 'Có',
                    created_by=current_user.id,
                    updated_by=current_user.id
                )
                
                db.session.add(product)
                db.session.flush()  # Get ID for audit log
                
                # Log audit trail
                new_values = {
                    'name': product.name,
                    'price': product.price,
                    'stock_quantity': product.stock_quantity,
                    'category_id': product.category_id
                }
                log_audit_action('product', product.id, 'INSERT', new_values=new_values, user_id=current_user.id)
                
                imported_count += 1
                
            except Exception as e:
                errors.append(f'Dòng {row_num}: {str(e)}')
        
        db.session.commit()
        
        message = f'Đã nhập {imported_count} sản phẩm thành công'
        if errors:
            message += f'. {len(errors)} lỗi xảy ra.'
        
        return jsonify({
            'success': True,
            'message': message,
            'imported_count': imported_count,
            'errors': errors[:10]  # Limit errors in response
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Lỗi hệ thống: {str(e)}'}), 500
@bp.route('/product/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = Product.query.get_or_404(id)
    
    if not current_user.is_admin:
        flash('Bạn không có quyền chỉnh sửa sản phẩm!', 'error')
        return redirect(url_for('main.index'))
    
    categories = Category.query.all()
    
    if request.method == 'POST':
        product.name = request.form.get('name')
        product.description = request.form.get('description')
        product.price = float(request.form.get('price'))
        product.stock_quantity = int(request.form.get('stock_quantity'))
        product.category_id = int(request.form.get('category_id'))
        product.discount_percent = float(request.form.get('discount_percent', 0))
        
        # Handle SKU
        sku = request.form.get('sku', '').strip()
        # Handle empty SKU - set to None to avoid unique constraint violation
        if not sku:
            sku = None
        product.sku = sku
        
        # Handle image upload
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    flash('Định dạng file không được hỗ trợ. Chỉ chấp nhận PNG, JPG, JPEG, GIF', 'error')
                    return render_template('products/edit.html', product=product, categories=categories)
                else:
                    # Check file size (max 5MB)
                    file.seek(0, os.SEEK_END)
                    file_length = file.tell()
                    file.seek(0)
                    if file_length > 5 * 1024 * 1024:  # 5MB
                        flash('Kích thước file không được vượt quá 5MB', 'error')
                        return render_template('products/edit.html', product=product, categories=categories)
                    else:
                        # Validate image dimensions
                        is_valid, msg = validate_image_dimensions(file.stream)
                        if not is_valid:
                            flash(msg, 'error')
                            return render_template('products/edit.html', product=product, categories=categories)
                        else:
                            # Reset file pointer after reading dimensions
                            file.seek(0)
                            
                        filename = secure_filename(file.filename)
                        # Add timestamp to avoid filename conflicts
                        import time
                        timestamp = str(int(time.time()))
                        name_part, ext = os.path.splitext(filename)
                        filename = f"{name_part}_{timestamp}{ext}"
                        
                        # Save file
                        upload_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'app', 'static', 'images', 'uploads')
                        os.makedirs(upload_path, exist_ok=True)
                        file.save(os.path.join(upload_path, filename))
                        
                        # Remove old image if exists
                        if product.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url)):
                            try:
                                os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url))
                            except:
                                pass
                        
                        product.image_url = f"static/images/uploads/{filename}"
        
        db.session.commit()
        
        flash('Cập nhật sản phẩm thành công!', 'success')
        return redirect(url_for('products.detail', id=product.id))
    
    return render_template('products/edit.html', product=product, categories=categories)

@bp.route('/product/<int:id>/delete', methods=['POST'])
@login_required
def delete_product(id):
    product = Product.query.get_or_404(id)
    
    if not current_user.is_admin:
        flash('Bạn không có quyền xóa sản phẩm!', 'error')
        return redirect(url_for('main.index'))
    
    # Remove image file if exists
    if product.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url)):
        try:
            os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url))
        except:
            pass
    
    db.session.delete(product)
    db.session.commit()
    
    flash('Xóa sản phẩm thành công!', 'success')
    return redirect(url_for('products.list_products'))

@bp.route('/product/<int:id>/toggle-availability', methods=['POST'])
@login_required
def toggle_availability(id):
    product = Product.query.get_or_404(id)
    
    if not current_user.is_admin:
        flash('Bạn không có quyền thay đổi trạng thái sản phẩm!', 'error')
        return redirect(url_for('main.index'))
    
    product.is_active = not product.is_active
    db.session.commit()
    
    status = "kích hoạt" if product.is_active else "vô hiệu hóa"
    flash(f'Sản phẩm đã được {status}!', 'success')
    return redirect(url_for('products.detail', id=id))

@bp.route('/categories')
def list_categories():
    categories = Category.query.all()
    return render_template('categories/list.html', categories=categories)

@bp.route('/category/<int:id>')
def category_detail(id):
    category = Category.query.get_or_404(id)
    page = request.args.get('page', 1, type=int)
    
    products = Product.query.filter_by(
        category_id=id, 
        is_active=True
    ).paginate(page=page, per_page=12, error_out=False)
    
    return render_template('categories/detail.html', 
                         category=category, 
                         products=products.items,
                         pagination=products)

@bp.route('/category/create', methods=['GET', 'POST'])
@login_required
def create_category():
    if not current_user.is_admin:
        flash('Bạn không có quyền tạo danh mục!', 'error')
        return redirect(url_for('main.index'))
    
    # Get all categories for parent selection (excluding inactive ones)
    categories = Category.query.filter_by(is_active=True).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        parent_id = request.form.get('parent_id')
        sort_order = request.form.get('sort_order', 0)
        seo_description = request.form.get('seo_description', '').strip()
        meta_keywords = request.form.get('meta_keywords', '').strip()
        
        # Validation
        errors = []
        
        if not name:
            errors.append('Tên danh mục không được để trống')
        elif len(name) < 2:
            errors.append('Tên danh mục phải có ít nhất 2 ký tự')
        elif Category.query.filter_by(name=name).first():
            errors.append('Tên danh mục đã tồn tại')
        
        if not description:
            errors.append('Mô tả không được để trống')
        elif len(description) < 10:
            errors.append('Mô tả phải có ít nhất 10 ký tự')
        
        try:
            sort_order = int(sort_order) if sort_order else 0
            if sort_order < 0:
                errors.append('Thứ tự sắp xếp không được âm')
        except ValueError:
            errors.append('Thứ tự sắp xếp không hợp lệ')
        
        # Validate parent category
        parent_category = None
        if parent_id:
            try:
                parent_id = int(parent_id)
                parent_category = Category.query.get(parent_id)
                if not parent_category:
                    errors.append('Danh mục cha không tồn tại')
                elif not parent_category.is_active:
                    errors.append('Danh mục cha không hoạt động')
                # Prevent circular references
                elif parent_category.id == int(request.form.get('id', 0)):
                    errors.append('Không thể chọn chính danh mục này làm danh mục cha')
            except ValueError:
                errors.append('Danh mục cha không hợp lệ')
        
        # File validation
        image_url = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    errors.append('Định dạng file không được hỗ trợ. Chỉ chấp nhận PNG, JPG, JPEG, GIF')
                else:
                    # Check file size (max 5MB)
                    file.seek(0, os.SEEK_END)
                    file_length = file.tell()
                    file.seek(0)
                    if file_length > 5 * 1024 * 1024:  # 5MB
                        errors.append('Kích thước file không được vượt quá 5MB')
                    else:
                        # Validate image dimensions
                        is_valid, msg = validate_image_dimensions(file.stream)
                        if not is_valid:
                            errors.append(msg)
                        else:
                            # Reset file pointer after reading dimensions
                            file.seek(0)
        
        # If validation fails, return errors
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('categories/create.html', categories=categories)
        
        # Handle image upload
        if 'image' in request.files and request.files['image'].filename != '':
            file = request.files['image']
            filename = secure_filename(file.filename)
            # Add timestamp to avoid filename conflicts
            import time
            timestamp = str(int(time.time()))
            name_part, ext = os.path.splitext(filename)
            filename = f"{name_part}_{timestamp}{ext}"
            
            # Save file
            upload_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'app', 'static', 'images', 'uploads')
            os.makedirs(upload_path, exist_ok=True)
            file.save(os.path.join(upload_path, filename))
            image_url = f"static/images/uploads/{filename}"
        
        # Create category
        category = Category(
            name=name,
            description=description,
            parent_id=parent_id if parent_id else None,
            sort_order=sort_order,
            image_url=image_url,
            seo_description=seo_description,
            meta_keywords=meta_keywords,
            is_active=True,
            created_by=current_user.id,
            updated_by=current_user.id
        )
        
        try:
            db.session.add(category)
            db.session.flush()  # Get the category ID for audit log
            
            # Log audit trail
            new_values = {
                'name': name,
                'parent_id': parent_id,
                'sort_order': sort_order
            }
            log_audit_action('category', category.id, 'INSERT', new_values=new_values, user_id=current_user.id)
            
            db.session.commit()
            
            flash('Tạo danh mục thành công!', 'success')
            return redirect(url_for('products.list_categories'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Lỗi khi tạo danh mục: {str(e)}', 'error')
            # Clean up uploaded file if database operation failed
            if image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), image_url)):
                try:
                    os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), image_url))
                except:
                    pass
    
    return render_template('categories/create.html', categories=categories)

@bp.route('/category/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_category(id):
    category = Category.query.get_or_404(id)
    
    if not current_user.is_admin:
        flash('Bạn không có quyền chỉnh sửa danh mục!', 'error')
        return redirect(url_for('main.index'))
    
    # Get all categories except current one for parent selection
    categories = Category.query.filter(
        Category.id != id,
        Category.is_active == True
    ).all()
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        parent_id = request.form.get('parent_id')
        sort_order = request.form.get('sort_order', 0)
        seo_description = request.form.get('seo_description', '').strip()
        meta_keywords = request.form.get('meta_keywords', '').strip()
        is_active = bool(request.form.get('is_active', True))
        
        # Validation
        errors = []
        
        if not name:
            errors.append('Tên danh mục không được để trống')
        elif len(name) < 2:
            errors.append('Tên danh mục phải có ít nhất 2 ký tự')
        else:
            # Check if another category with same name exists
            existing_category = Category.query.filter(
                Category.name == name,
                Category.id != id
            ).first()
            if existing_category:
                errors.append('Tên danh mục đã tồn tại')
        
        if not description:
            errors.append('Mô tả không được để trống')
        elif len(description) < 10:
            errors.append('Mô tả phải có ít nhất 10 ký tự')
        
        try:
            sort_order = int(sort_order) if sort_order else 0
            if sort_order < 0:
                errors.append('Thứ tự sắp xếp không được âm')
        except ValueError:
            errors.append('Thứ tự sắp xếp không hợp lệ')
        
        # Validate parent category
        parent_category = None
        if parent_id:
            try:
                parent_id = int(parent_id)
                parent_category = Category.query.get(parent_id)
                if not parent_category:
                    errors.append('Danh mục cha không tồn tại')
                elif not parent_category.is_active:
                    errors.append('Danh mục cha không hoạt động')
                # Prevent circular references
                elif parent_category.id == id:
                    errors.append('Không thể chọn chính danh mục này làm danh mục cha')
                # Prevent child becoming parent of its own ancestor
                elif category.is_descendant_of(parent_category):
                    errors.append('Không thể chọn danh mục con làm danh mục cha')
            except ValueError:
                errors.append('Danh mục cha không hợp lệ')
        
        # Check if deactivating category with active children
        if not is_active and category.children.filter_by(is_active=True).count() > 0:
            errors.append('Không thể vô hiệu hóa danh mục có danh mục con đang hoạt động')
        
        # File validation
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    errors.append('Định dạng file không được hỗ trợ. Chỉ chấp nhận PNG, JPG, JPEG, GIF')
                else:
                    # Check file size (max 5MB)
                    file.seek(0, os.SEEK_END)
                    file_length = file.tell()
                    file.seek(0)
                    if file_length > 5 * 1024 * 1024:  # 5MB
                        errors.append('Kích thước file không được vượt quá 5MB')
                    else:
                        # Validate image dimensions
                        is_valid, msg = validate_image_dimensions(file.stream)
                        if not is_valid:
                            errors.append(msg)
                        else:
                            # Reset file pointer after reading dimensions
                            file.seek(0)
        
        # If validation fails, return errors
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('categories/edit.html', category=category, categories=categories)
        
        # Log audit trail for changes
        old_values = {}
        new_values = {}
        
        if category.name != name:
            old_values['name'] = category.name
            new_values['name'] = name
            category.name = name
            
        if category.description != description:
            old_values['description'] = category.description
            new_values['description'] = description
            category.description = description
            
        if category.parent_id != (parent_id if parent_id else None):
            old_values['parent_id'] = category.parent_id
            new_values['parent_id'] = parent_id if parent_id else None
            category.parent_id = parent_id if parent_id else None
            
        if category.sort_order != sort_order:
            old_values['sort_order'] = category.sort_order
            new_values['sort_order'] = sort_order
            category.sort_order = sort_order
            
        if category.is_active != is_active:
            old_values['is_active'] = category.is_active
            new_values['is_active'] = is_active
            category.is_active = is_active
            
        if category.seo_description != seo_description:
            old_values['seo_description'] = category.seo_description
            new_values['seo_description'] = seo_description
            category.seo_description = seo_description
            
        if category.meta_keywords != meta_keywords:
            old_values['meta_keywords'] = category.meta_keywords
            new_values['meta_keywords'] = meta_keywords
            category.meta_keywords = meta_keywords
        
        # Handle image upload
        if 'image' in request.files and request.files['image'].filename != '':
            file = request.files['image']
            filename = secure_filename(file.filename)
            # Add timestamp to avoid filename conflicts
            import time
            timestamp = str(int(time.time()))
            name_part, ext = os.path.splitext(filename)
            filename = f"{name_part}_{timestamp}{ext}"
            
            # Save file
            upload_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'app', 'static', 'images', 'uploads')
            os.makedirs(upload_path, exist_ok=True)
            file.save(os.path.join(upload_path, filename))
            
            # Remove old image if exists
            if category.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), category.image_url)):
                try:
                    os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), category.image_url))
                except:
                    pass
            
            old_values['image_url'] = category.image_url
            new_values['image_url'] = f"static/images/uploads/{filename}"
            category.image_url = f"static/images/uploads/{filename}"
        
        # Update timestamps and user
        category.updated_by = current_user.id
        category.updated_at = datetime.utcnow()
        
        try:
            if old_values:  # Only log if changes were made
                log_audit_action('category', category.id, 'UPDATE', old_values=old_values, new_values=new_values, user_id=current_user.id)
            
            db.session.commit()
            
            flash('Cập nhật danh mục thành công!', 'success')
            return redirect(url_for('products.list_categories'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Lỗi khi cập nhật danh mục: {str(e)}', 'error')
    
    return render_template('categories/edit.html', category=category, categories=categories)

def is_descendant_of(self, ancestor):
    """Check if this category is a descendant of the given ancestor"""
    current = self
    while current.parent:
        if current.parent.id == ancestor.id:
            return True
        current = current.parent
    return False

# Add the method to Category model dynamically
Category.is_descendant_of = is_descendant_of

@bp.route('/category/<int:id>/delete', methods=['POST'])
@login_required
def delete_category(id):
    category = Category.query.get_or_404(id)
    
    if not current_user.is_admin:
        flash('Bạn không có quyền xóa danh mục!', 'error')
        return redirect(url_for('main.index'))
    
    # Check if category has products
    if category.products:
        flash('Không thể xóa danh mục đang chứa sản phẩm!', 'error')
        return redirect(url_for('products.list_categories'))
    
    # Check if category has child categories
    if category.children.count() > 0:
        flash('Không thể xóa danh mục có danh mục con!', 'error')
        return redirect(url_for('products.list_categories'))
    
    try:
        # Log audit trail
        old_values = {
            'name': category.name,
            'description': category.description,
            'parent_id': category.parent_id
        }
        log_audit_action('category', category.id, 'DELETE', old_values=old_values, user_id=current_user.id)
        
        # Remove image file if exists
        if category.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), category.image_url)):
            try:
                os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), category.image_url))
            except Exception as e:
                current_app.logger.error(f"Failed to delete category image {category.image_url}: {e}")
        
        db.session.delete(category)
        db.session.commit()
        
        flash('Xóa danh mục thành công!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Lỗi khi xóa danh mục: {str(e)}', 'error')
    
    return redirect(url_for('products.list_categories'))

@bp.route('/category/<int:id>/toggle-status', methods=['POST'])
@login_required
def toggle_category_status(id):
    """Toggle category active/inactive status"""
    if not current_user.is_admin:
        return jsonify({'error': 'Không có quyền thực hiện thao tác này'}), 403
    
    category = Category.query.get_or_404(id)
    
    # Check if deactivating category with active children
    if category.is_active and category.children.filter_by(is_active=True).count() > 0:
        return jsonify({'error': 'Không thể vô hiệu hóa danh mục có danh mục con đang hoạt động'}), 400
    
    try:
        old_status = category.is_active
        category.is_active = not category.is_active
        category.updated_by = current_user.id
        category.updated_at = datetime.utcnow()
        
        # Log audit trail
        old_values = {'is_active': old_status}
        new_values = {'is_active': category.is_active}
        log_audit_action('category', category.id, 'UPDATE', old_values=old_values, new_values=new_values, user_id=current_user.id)
        
        db.session.commit()
        
        status_text = "kích hoạt" if category.is_active else "vô hiệu hóa"
        return jsonify({
            'success': True,
            'message': f'Danh mục đã được {status_text}!',
            'is_active': category.is_active
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Lỗi hệ thống: {str(e)}'}), 500

@bp.route('/categories/reorder', methods=['POST'])
@login_required
def reorder_categories():
    """Reorder categories with drag and drop"""
    if not current_user.is_admin:
        return jsonify({'error': 'Không có quyền thực hiện thao tác này'}), 403
    
    try:
        data = request.json
        category_orders = data.get('category_orders', [])
        
        updated_count = 0
        errors = []
        
        for item in category_orders:
            category_id = item.get('id')
            new_order = item.get('order')
            
            if not category_id or new_order is None:
                continue
                
            try:
                category = Category.query.get(category_id)
                if category:
                    old_order = category.sort_order
                    if old_order != new_order:
                        category.sort_order = new_order
                        category.updated_by = current_user.id
                        category.updated_at = datetime.utcnow()
                        
                        # Log audit trail
                        log_audit_action('category', category.id, 'UPDATE', 
                                       old_values={'sort_order': old_order}, 
                                       new_values={'sort_order': new_order}, 
                                       user_id=current_user.id)
                        updated_count += 1
            except Exception as e:
                errors.append(f'Lỗi khi cập nhật danh mục ID {category_id}: {str(e)}')
        
        db.session.commit()
        
        message = f'Đã cập nhật thứ tự {updated_count} danh mục'
        if errors:
            message += f'. {len(errors)} lỗi xảy ra.'
        
        return jsonify({
            'success': True,
            'message': message,
            'updated_count': updated_count,
            'errors': errors
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Lỗi hệ thống: {str(e)}'}), 500

@bp.route('/upload/<filename>')
def uploaded_file(filename):
    return send_from_directory(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'app', 'static', 'images', 'uploads'), filename)