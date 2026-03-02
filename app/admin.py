from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from .models import User, Product, Order, Category, Review
from . import db
from datetime import datetime, timedelta
import json
import os

bp = Blueprint('admin', __name__)

@bp.route('/admin/')
@login_required
def index():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    # Get statistics
    total_users = User.query.count()
    total_products = Product.query.count()
    total_orders = Order.query.count()
    total_categories = Category.query.count()
    
    # Get recent orders
    recent_orders = Order.query.order_by(Order.order_date.desc()).limit(5).all()
    
    # Get recent users
    recent_users = User.query.order_by(User.date_registered.desc()).limit(5).all()
    
    # Get pending reviews
    pending_reviews = Review.query.filter_by(is_approved=False).count()
    
    return render_template('admin/index.html',
                         total_users=total_users,
                         total_products=total_products,
                         total_orders=total_orders,
                         total_categories=total_categories,
                         recent_orders=recent_orders,
                         recent_users=recent_users,
                         pending_reviews=pending_reviews)

@bp.route('/admin/users')
@login_required
def users():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    users = User.query.paginate(page=page, per_page=10, error_out=False)
    
    return render_template('admin/users.html', users=users)

@bp.route('/admin/user/<int:user_id>/toggle-admin', methods=['POST'])
@login_required
def toggle_admin(user_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Bạn không thể thay đổi quyền của chính mình!', 'error')
        return redirect(url_for('admin.users'))
    
    user.is_admin = not user.is_admin
    db.session.commit()
    
    status = "quản trị viên" if user.is_admin else "người dùng thường"
    flash(f'Người dùng đã được chuyển thành {status}!', 'success')
    return redirect(url_for('admin.users'))

@bp.route('/admin/user/<int:user_id>/toggle-active', methods=['POST'])
@login_required
def toggle_user_active(user_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('main.index'))
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Bạn không thể vô hiệu hóa tài khoản của chính mình!', 'error')
        return redirect(url_for('admin.users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = "kích hoạt" if user.is_active else "vô hiệu hóa"
    flash(f'Tài khoản người dùng đã được {status}!', 'success')
    return redirect(url_for('admin.users'))

@bp.route('/admin/orders')
@login_required
def orders():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    orders = Order.query.order_by(Order.order_date.desc()).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('admin/orders.html', orders=orders)


@bp.route('/admin/order/<int:order_id>/update-status', methods=['POST'])
@login_required
def update_order_status(order_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('main.index'))
    
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')
    
    valid_statuses = ['pending', 'confirmed', 'shipped', 'delivered', 'cancelled']
    if new_status not in valid_statuses:
        flash('Trạng thái không hợp lệ!', 'error')
        return redirect(url_for('admin.orders'))
    
    # Update status and related fields
    old_status = order.status
    order.status = new_status
    
    # Set appropriate date fields based on status
    if new_status == 'shipped' and old_status != 'shipped':
        order.shipped_date = datetime.utcnow()
    elif new_status == 'delivered' and old_status != 'delivered':
        order.delivered_date = datetime.utcnow()
    elif new_status == 'cancelled' and old_status != 'cancelled':
        order.cancelled_date = datetime.utcnow()
    
    db.session.commit()
    
    flash(f'Trạng thái đơn hàng #{order_id} đã được cập nhật thành {new_status}!', 'success')
    return redirect(url_for('admin.orders'))


@bp.route('/admin/order/<int:order_id>/update-payment-status', methods=['POST'])
@login_required
def update_payment_status(order_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('main.index'))
    
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('payment_status')
    
    valid_statuses = ['pending', 'paid', 'refunded', 'failed']
    if new_status not in valid_statuses:
        flash('Trạng thái thanh toán không hợp lệ!', 'error')
        return redirect(url_for('admin.orders'))
    
    old_status = order.payment_status
    order.payment_status = new_status
    db.session.commit()
    
    flash(f'Trạng thái thanh toán đơn hàng #{order_id} đã được cập nhật thành {new_status}!', 'success')
    return redirect(url_for('admin.orders'))

@bp.route('/admin/products')
@login_required
def products():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    products = Product.query.paginate(page=page, per_page=10, error_out=False)
    
    return render_template('admin/products.html', products=products)


@bp.route('/admin/product/<int:product_id>/toggle-active', methods=['POST'])
@login_required
def toggle_product_active(product_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('main.index'))
    
    product = Product.query.get_or_404(product_id)
    product.is_active = not product.is_active
    db.session.commit()
    
    status = "kích hoạt" if product.is_active else "vô hiệu hóa"
    flash(f'Sản phẩm "{product.name}" đã được {status}!', 'success')
    return redirect(url_for('admin.products'))

@bp.route('/admin/categories')
@login_required
def categories():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    categories = Category.query.all()
    
    return render_template('admin/categories.html', categories=categories)


@bp.route('/admin/category/<int:category_id>/toggle-active', methods=['POST'])
@login_required
def toggle_category_active(category_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('main.index'))
    
    category = Category.query.get_or_404(category_id)
    category.is_active = not category.is_active
    db.session.commit()
    
    status = "kích hoạt" if category.is_active else "vô hiệu hóa"
    flash(f'Danh mục "{category.name}" đã được {status}!', 'success')
    return redirect(url_for('admin.categories'))

@bp.route('/admin/reviews')
@login_required
def reviews():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    page = request.args.get('page', 1, type=int)
    reviews = Review.query.join(Product).join(User).order_by(Review.created_at.desc()).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('admin/reviews.html', reviews=reviews)

@bp.route('/admin/review/<int:review_id>/approve', methods=['POST'])
@login_required
def approve_review(review_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('admin.reviews'))
    
    review = Review.query.get_or_404(review_id)
    review.is_approved = True
    db.session.commit()
    
    flash('Đánh giá đã được duyệt!', 'success')
    return redirect(url_for('admin.reviews'))

@bp.route('/admin/review/<int:review_id>/reject', methods=['POST'])
@login_required
def reject_review(review_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('admin.reviews'))
    
    review = Review.query.get_or_404(review_id)
    db.session.delete(review)
    db.session.commit()
    
    flash('Đánh giá đã bị từ chối và xóa!', 'success')
    return redirect(url_for('admin.reviews'))

@bp.route('/admin/product/<int:product_id>/delete', methods=['POST'])
@login_required
def delete_product(product_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('admin.products'))
    
    product = Product.query.get_or_404(product_id)
    
    # Remove image file if exists
    if product.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url)):
        try:
            os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), product.image_url))
        except:
            pass
    
    db.session.delete(product)
    db.session.commit()
    
    flash(f'Sản phẩm "{product.name}" đã được xóa thành công!', 'success')
    return redirect(url_for('admin.products'))

@bp.route('/admin/user/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('admin.users'))
    
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('Bạn không thể xóa tài khoản của chính mình!', 'error')
        return redirect(url_for('admin.users'))
    
    # Don't delete user if they have orders
    user_orders = Order.query.filter_by(user_id=user.id).count()
    if user_orders > 0:
        flash('Không thể xóa người dùng vì họ đã có đơn hàng!', 'error')
        return redirect(url_for('admin.users'))
    
    db.session.delete(user)
    db.session.commit()
    
    flash(f'Người dùng "{user.username}" đã được xóa thành công!', 'success')
    return redirect(url_for('admin.users'))

@bp.route('/admin/category/<int:category_id>/delete', methods=['POST'])
@login_required
def delete_category(category_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('admin.categories'))
    
    category = Category.query.get_or_404(category_id)
    
    # Don't delete category if it has products
    category_products = Product.query.filter_by(category_id=category.id).count()
    if category_products > 0:
        flash('Không thể xóa danh mục vì vẫn còn sản phẩm bên trong!', 'error')
        return redirect(url_for('admin.categories'))
    
    # Remove image file if exists
    if category.image_url and os.path.exists(os.path.join(os.path.dirname(os.path.dirname(__file__)), category.image_url)):
        try:
            os.remove(os.path.join(os.path.dirname(os.path.dirname(__file__)), category.image_url))
        except:
            pass
    
    db.session.delete(category)
    db.session.commit()
    
    flash(f'Danh mục "{category.name}" đã được xóa thành công!', 'success')
    return redirect(url_for('admin.categories'))


@bp.route('/admin/order/<int:order_id>/delete', methods=['POST'])
@login_required
def delete_order(order_id):
    if not current_user.is_admin:
        flash('Bạn không có quyền thực hiện hành động này!', 'error')
        return redirect(url_for('admin.orders'))
    
    order = Order.query.get_or_404(order_id)
    
    # Don't delete order if it's already been processed
    if order.status in ['shipped', 'delivered']:
        flash('Không thể xóa đơn hàng đã được giao!', 'error')
        return redirect(url_for('admin.orders'))
    
    db.session.delete(order)
    db.session.commit()
    
    flash(f'Đơn hàng #{order.id} đã được xóa thành công!', 'success')
    return redirect(url_for('admin.orders'))


@bp.route('/admin/reports')
@login_required
def reports():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    # Sales data for chart
    # Get sales data for the last 30 days
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    daily_sales = db.session.query(
        db.func.date(Order.order_date).label('date'),
        db.func.sum(Order.total_amount).label('total_sales'),
        db.func.count(Order.id).label('order_count')
    ).filter(
        Order.order_date >= thirty_days_ago,
        Order.status.in_(['confirmed', 'shipped', 'delivered'])
    ).group_by(db.func.date(Order.order_date)).order_by(db.func.date(Order.order_date)).all()
    
    # Prepare data for chart
    dates = [str(sale.date) for sale in daily_sales]
    sales_amounts = [float(sale.total_sales) for sale in daily_sales]
    order_counts = [sale.order_count for sale in daily_sales]
    
    # Top selling products
    top_products = db.session.query(
        Product.name,
        db.func.sum(OrderItem.quantity).label('total_sold')
    ).join(OrderItem).join(Order).filter(
        Order.status.in_(['confirmed', 'shipped', 'delivered'])
    ).group_by(Product.id).order_by(db.func.sum(OrderItem.quantity).desc()).limit(10).all()
    
    product_names = [product.name for product in top_products]
    product_quantities = [product.total_sold for product in top_products]
    
    # Order status distribution
    status_counts = db.session.query(
        Order.status,
        db.func.count(Order.id).label('count')
    ).group_by(Order.status).all()
    
    status_labels = [status.status for status in status_counts]
    status_values = [status.count for status in status_counts]
    
    return render_template('admin/reports.html',
                         dates=json.dumps(dates),
                         sales_amounts=json.dumps(sales_amounts),
                         order_counts=json.dumps(order_counts),
                         product_names=json.dumps(product_names),
                         product_quantities=json.dumps(product_quantities),
                         status_labels=json.dumps(status_labels),
                         status_values=json.dumps(status_values))