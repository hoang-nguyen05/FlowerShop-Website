from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from .models import Product, Category, Order, User, Review
from . import db

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    # Get all categories
    categories = Category.query.all()
    
    # Get featured products (active products ordered by creation date)
    # Ensure Hoa Quynh products are included
    featured_products = Product.query.filter_by(is_active=True).order_by(Product.created_at.desc()).limit(8).all()
    
    # Add Hoa Quynh products if not already in featured
    hoa_quynh_products = Product.query.join(Category).filter(
        Category.name == 'Hoa Quỳnh',
        Product.is_active == True
    ).all()
    
    # Ensure at least one Hoa Quynh product is in featured
    hoa_quynh_in_featured = any(p.category_obj.name == 'Hoa Quỳnh' for p in featured_products)
    if not hoa_quynh_in_featured and hoa_quynh_products:
        # Replace last product with Hoa Quynh
        if len(featured_products) >= 8:
            featured_products = featured_products[:-1]
        featured_products.append(hoa_quynh_products[0])
    
    # Get top-rated products
    top_rated_products = []
    # For simplicity, we'll just get active products with some reviews
    products_with_reviews = Product.query.join(Review).filter(Product.is_active==True).distinct().limit(4).all()
    
    return render_template('index.html', 
                         featured_products=featured_products, 
                         categories=categories,
                         top_rated_products=products_with_reviews)

@bp.route('/about')
def about():
    return render_template('about.html')

@bp.route('/contact')
def contact():
    return render_template('contact.html')

@bp.route('/search')
def search():
    query = request.args.get('q', '').strip()
    category_id = request.args.get('category', type=int)
    
    products = Product.query.filter(Product.is_active==True)
    
    if query:
        products = products.filter(Product.name.contains(query) | Product.description.contains(query))
    
    if category_id:
        products = products.filter(Product.category_id == category_id)
    
    products = products.all()
    
    categories = Category.query.all()
    
    return render_template('search_results.html', 
                         products=products, 
                         query=query, 
                         categories=categories,
                         selected_category=category_id)

@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_admin:
        # Admin dashboard
        total_users = User.query.count()
        total_products = Product.query.count()
        total_orders = Order.query.count()
        pending_orders = Order.query.filter_by(status='pending').count()
        
        return render_template('admin/dashboard.html',
                             total_users=total_users,
                             total_products=total_products,
                             total_orders=total_orders,
                             pending_orders=pending_orders)
    else:
        # Regular user dashboard
        user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.order_date.desc()).limit(5).all()
        return render_template('user/dashboard.html', orders=user_orders)

@bp.route('/admin')
@login_required
def admin_panel():
    if not current_user.is_admin:
        flash('Bạn không có quyền truy cập vào khu vực quản trị!', 'error')
        return redirect(url_for('main.index'))
    
    return render_template('admin/index.html')

@bp.route('/chat')
def chat_page():
    return render_template('chat.html')