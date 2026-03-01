from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify, current_app
from flask_login import login_required, current_user
from .models import Order, OrderItem, Product, User
from . import db
from datetime import datetime
from sqlalchemy import or_, and_
import csv
import io

bp = Blueprint('orders', __name__)

@bp.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    products = []
    total = 0
    
    for item in cart_items:
        product = Product.query.get(item['product_id'])
        if product:
            item_total = product.discounted_price * item['quantity']
            products.append({
                'product': product,
                'quantity': item['quantity'],
                'item_total': item_total
            })
            total += item_total
    
    return render_template('orders/cart.html', cart_items=products, total=total)

@bp.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.stock_quantity <= 0:
        flash('Sản phẩm này hiện đang hết hàng!', 'error')
        return redirect(url_for('products.detail', id=product_id))
    
    quantity = int(request.form.get('quantity', 1))
    
    if quantity > product.stock_quantity:
        flash(f'Chỉ còn {product.stock_quantity} sản phẩm trong kho!', 'error')
        return redirect(url_for('products.detail', id=product_id))
    
    cart = session.get('cart', [])
    
    # Check if product already in cart
    item_exists = False
    for item in cart:
        if item['product_id'] == product_id:
            new_quantity = item['quantity'] + quantity
            if new_quantity > product.stock_quantity:
                flash(f'Tổng số lượng yêu cầu vượt quá số lượng trong kho ({product.stock_quantity})!', 'error')
                return redirect(url_for('products.detail', id=product_id))
            item['quantity'] = new_quantity
            item_exists = True
            break
    
    if not item_exists:
        cart.append({'product_id': product_id, 'quantity': quantity})
    
    session['cart'] = cart
    flash('Sản phẩm đã được thêm vào giỏ hàng!', 'success')
    
    return redirect(url_for('orders.cart'))

@bp.route('/cart/remove/<int:product_id>')
def remove_from_cart(product_id):
    cart = session.get('cart', [])
    cart = [item for item in cart if item['product_id'] != product_id]
    session['cart'] = cart
    flash('Sản phẩm đã được xóa khỏi giỏ hàng!', 'success')
    return redirect(url_for('orders.cart'))


@bp.route('/buy_now/<int:product_id>', methods=['POST'])
def buy_now(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.stock_quantity <= 0:
        flash('Sản phẩm này hiện đang hết hàng!', 'error')
        return redirect(url_for('products.detail', id=product_id))
    
    quantity = int(request.form.get('quantity', 1))
    
    if quantity > product.stock_quantity:
        flash(f'Chỉ còn {product.stock_quantity} sản phẩm trong kho!', 'error')
        return redirect(url_for('products.detail', id=product_id))
    
    # Tạo giỏ hàng tạm thời chỉ chứa sản phẩm này
    temp_cart = [{'product_id': product_id, 'quantity': quantity}]
    session['cart'] = temp_cart
    flash('Sản phẩm đã được thêm vào giỏ hàng!', 'success')
    
    return redirect(url_for('orders.checkout'))

@bp.route('/cart/update/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    product = Product.query.get_or_404(product_id)
    quantity = int(request.form.get('quantity', 1))
    
    if quantity <= 0:
        return redirect(url_for('orders.remove_from_cart', product_id=product_id))
    
    if quantity > product.stock_quantity:
        flash(f'Chỉ còn {product.stock_quantity} sản phẩm trong kho!', 'error')
        return redirect(url_for('orders.cart'))
    
    cart = session.get('cart', [])
    for item in cart:
        if item['product_id'] == product_id:
            item['quantity'] = quantity
            break
    
    session['cart'] = cart
    flash('Giỏ hàng đã được cập nhật!', 'success')
    return redirect(url_for('orders.cart'))

@bp.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    cart_items = session.get('cart', [])
    
    if not cart_items:
        flash('Giỏ hàng của bạn đang trống!', 'warning')
        return redirect(url_for('orders.cart'))
    
    # Verify products and quantities are still available
    products_data = []
    total_amount = 0
    
    for item in cart_items:
        product = Product.query.get(item['product_id'])
        if not product:
            flash(f'Sản phẩm không tồn tại!', 'error')
            continue
        
        if item['quantity'] > product.stock_quantity:
            flash(f'Sản phẩm {product.name} không đủ số lượng trong kho!', 'error')
            continue
            
        item_total = product.discounted_price * item['quantity']
        products_data.append({
            'product': product,
            'quantity': item['quantity'],
            'price': product.discounted_price,
            'item_total': item_total
        })
        total_amount += item_total
    
    if not products_data:
        flash('Không có sản phẩm hợp lệ trong giỏ hàng!', 'error')
        return redirect(url_for('orders.cart'))
    
    if request.method == 'POST':
        shipping_address = request.form.get('shipping_address')
        notes = request.form.get('notes', '')
        
        if not shipping_address:
            flash('Vui lòng nhập địa chỉ giao hàng!', 'error')
            return render_template('orders/checkout.html', 
                                 cart_items=products_data, 
                                 total=total_amount)
        
        # Create order
        order = Order(
            user_id=current_user.id,
            total_amount=total_amount,
            shipping_address=shipping_address,
            notes=notes
        )
        
        db.session.add(order)
        db.session.flush()  # To get the order ID
        
        # Create order items and update stock
        for item_data in products_data:
            order_item = OrderItem(
                order_id=order.id,
                product_id=item_data['product'].id,
                quantity=item_data['quantity'],
                price=item_data['price']
            )
            db.session.add(order_item)
            
            # Update stock quantity
            item_data['product'].stock_quantity -= item_data['quantity']
        
        db.session.commit()
        
        # Clear cart
        session.pop('cart', None)
        
        flash('Đặt hàng thành công! Đơn hàng sẽ được xử lý sớm nhất.', 'success')
        return redirect(url_for('orders.order_detail', id=order.id))
    
    return render_template('orders/checkout.html', 
                         cart_items=products_data, 
                         total=total_amount)

@bp.route('/orders')
@login_required
def list_orders():
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    customer_search = request.args.get('customer', '').strip()
    min_amount = request.args.get('min_amount', type=float)
    max_amount = request.args.get('max_amount', type=float)
    sort_by = request.args.get('sort', 'newest')  # newest, oldest, amount_asc, amount_desc
    
    if current_user.is_admin:
        orders_query = Order.query
    else:
        orders_query = Order.query.filter_by(user_id=current_user.id)
    
    # Apply status filter
    if status_filter:
        orders_query = orders_query.filter_by(status=status_filter)
    
    # Apply date range filter
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            orders_query = orders_query.filter(Order.order_date >= date_from_obj)
        except ValueError:
            flash('Ngày bắt đầu không hợp lệ', 'error')
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
            # Add one day to include the entire end date
            date_to_obj = date_to_obj.replace(hour=23, minute=59, second=59)
            orders_query = orders_query.filter(Order.order_date <= date_to_obj)
        except ValueError:
            flash('Ngày kết thúc không hợp lệ', 'error')
    
    # Apply customer search (admin only)
    if current_user.is_admin and customer_search:
        orders_query = orders_query.join(User).filter(
            or_(
                User.username.contains(customer_search),
                User.first_name.contains(customer_search),
                User.last_name.contains(customer_search),
                User.email.contains(customer_search)
            )
        )
    
    # Apply amount range filter
    if min_amount is not None:
        orders_query = orders_query.filter(Order.total_amount >= min_amount)
    if max_amount is not None:
        orders_query = orders_query.filter(Order.total_amount <= max_amount)
    
    # Apply sorting
    if sort_by == 'newest':
        orders_query = orders_query.order_by(Order.order_date.desc())
    elif sort_by == 'oldest':
        orders_query = orders_query.order_by(Order.order_date.asc())
    elif sort_by == 'amount_asc':
        orders_query = orders_query.order_by(Order.total_amount.asc())
    elif sort_by == 'amount_desc':
        orders_query = orders_query.order_by(Order.total_amount.desc())
    
    # Pagination
    orders = orders_query.paginate(page=page, per_page=10, error_out=False)
    
    # Get filter statistics (admin only)
    stats = {}
    if current_user.is_admin:
        stats['total_orders'] = Order.query.count()
        stats['pending_orders'] = Order.query.filter_by(status='pending').count()
        stats['confirmed_orders'] = Order.query.filter_by(status='confirmed').count()
        stats['shipped_orders'] = Order.query.filter_by(status='shipped').count()
        stats['delivered_orders'] = Order.query.filter_by(status='delivered').count()
        stats['cancelled_orders'] = Order.query.filter_by(status='cancelled').count()
    
    return render_template('orders/list.html', 
                         orders=orders.items,
                         pagination=orders,
                         status_filter=status_filter,
                         date_from=date_from,
                         date_to=date_to,
                         customer_search=customer_search,
                         min_amount=min_amount,
                         max_amount=max_amount,
                         sort_by=sort_by,
                         stats=stats)

@bp.route('/order/<int:id>')
@login_required
def order_detail(id):
    order = Order.query.get_or_404(id)
    
    # Check if user is authorized to view this order
    if not current_user.is_admin and order.user_id != current_user.id:
        flash('Bạn không có quyền xem đơn hàng này!', 'error')
        return redirect(url_for('orders.list_orders'))
    
    return render_template('orders/detail.html', order=order)

@bp.route('/order/<int:id>/cancel', methods=['POST'])
@login_required
def cancel_order(id):
    order = Order.query.get_or_404(id)
    
    # Check if user is authorized to cancel this order
    if not current_user.is_admin and order.user_id != current_user.id:
        flash('Bạn không có quyền hủy đơn hàng này!', 'error')
        return redirect(url_for('orders.list_orders'))
    
    # Only allow cancellation if order is still pending
    if order.status != 'pending':
        flash('Chỉ có thể hủy đơn hàng đang chờ xử lý!', 'error')
        return redirect(url_for('orders.order_detail', id=id))
    
    # Restore stock quantities
    for item in order.items:
        product = Product.query.get(item.product_id)
        if product:
            product.stock_quantity += item.quantity
    
    order.status = 'cancelled'
    db.session.commit()
    
    flash('Đơn hàng đã được hủy!', 'success')
    return redirect(url_for('orders.order_detail', id=id))

@bp.route('/orders/export', methods=['GET'])
@login_required
def export_orders():
    """Export orders to CSV"""
    if not current_user.is_admin:
        flash('Không có quyền thực hiện thao tác này', 'error')
        return redirect(url_for('orders.list_orders'))
    
    try:
        # Get all orders with related data
        orders = db.session.query(Order, User).join(User).all()
        
        # Create CSV in memory
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'ID', 'Khách hàng', 'Email', 'Ngày đặt', 'Tổng tiền', 'Trạng thái', 
            'Địa chỉ giao hàng', 'Phương thức thanh toán', 'Trạng thái thanh toán',
            'Ngày giao', 'Ngày hủy', 'Lý do hủy'
        ])
        
        # Write data
        for order, user in orders:
            writer.writerow([
                order.id,
                f"{user.first_name} {user.last_name}",
                user.email,
                order.order_date.strftime('%Y-%m-%d %H:%M:%S') if order.order_date else '',
                order.total_amount,
                order.status,
                order.shipping_address or '',
                order.payment_method or '',
                order.payment_status or '',
                order.shipped_date.strftime('%Y-%m-%d %H:%M:%S') if order.shipped_date else '',
                order.cancelled_date.strftime('%Y-%m-%d %H:%M:%S') if order.cancelled_date else '',
                order.cancellation_reason or ''
            ])
        
        # Return CSV file
        output.seek(0)
        from flask import Response
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={'Content-Disposition': 'attachment; filename=orders_export.csv'}
        )
        
    except Exception as e:
        flash(f'Lỗi khi xuất file: {str(e)}', 'error')
        return redirect(url_for('orders.list_orders'))

@bp.route('/order/<int:id>/update-status', methods=['POST'])
@login_required
def update_order_status(id):
    if not current_user.is_admin:
        flash('Chỉ quản trị viên mới có thể cập nhật trạng thái đơn hàng!', 'error')
        return redirect(url_for('orders.list_orders'))
    
    order = Order.query.get_or_404(id)
    new_status = request.form.get('status')
    
    valid_statuses = ['pending', 'confirmed', 'shipped', 'delivered', 'cancelled']
    if new_status not in valid_statuses:
        flash('Trạng thái không hợp lệ!', 'error')
        return redirect(url_for('orders.order_detail', id=id))
    
    # Handle status transitions with proper timestamps
    old_status = order.status
    order.status = new_status
    
    if new_status == 'shipped' and old_status != 'shipped':
        order.shipped_date = datetime.utcnow()
    elif new_status == 'delivered' and old_status != 'delivered':
        order.delivered_date = datetime.utcnow()
    elif new_status == 'cancelled' and old_status != 'cancelled':
        order.cancelled_date = datetime.utcnow()
        order.cancellation_reason = request.form.get('cancellation_reason', '')
    
    order.updated_by = current_user.id
    order.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    flash(f'Trạng thái đơn hàng đã được cập nhật thành {new_status}!', 'success')
    return redirect(url_for('orders.order_detail', id=id))