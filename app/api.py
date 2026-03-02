from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from .models import Product, Category, Review, Order
from . import db
import os

# OpenAI API (tùy chọn)
try:
    from openai import OpenAI
    import os
    OPENAI_AVAILABLE = bool(os.environ.get('OPENAI_API_KEY'))
    client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY', '')) if os.environ.get('OPENAI_API_KEY') else None
except ImportError:
    OPENAI_AVAILABLE = False
    client = None

bp = Blueprint('api', __name__)

@bp.route('/api/products/search')
def search_products():
    query = request.args.get('q', '').strip()
    category_id = request.args.get('category', type=int)
    
    products = Product.query.filter(Product.is_active==True)
    
    if query:
        products = products.filter(Product.name.contains(query) | Product.description.contains(query))
    
    if category_id:
        products = products.filter(Product.category_id == category_id)
    
    products = products.limit(10).all()  # Limit results for API
    
    result = []
    for product in products:
        result.append({
            'id': product.id,
            'name': product.name,
            'price': product.price,
            'discounted_price': product.discounted_price,
            'image_url': product.image_url,
            'category': product.category_obj.name if product.category_obj else 'N/A'
        })
    
    return jsonify(result)

@bp.route('/api/product/<int:product_id>/reviews', methods=['POST'])
@login_required
def add_review(product_id):
    product = Product.query.get_or_404(product_id)
    
    rating = int(request.form.get('rating', 0))
    comment = request.form.get('comment', '').strip()
    
    if not (1 <= rating <= 5):
        return jsonify({'success': False, 'message': 'Đánh giá phải từ 1 đến 5 sao!'}), 400
    
    if len(comment) < 5:
        return jsonify({'success': False, 'message': 'Bình luận phải có ít nhất 5 ký tự!'}), 400
    
    # Check if user already reviewed this product
    existing_review = Review.query.filter_by(user_id=current_user.id, product_id=product_id).first()
    if existing_review:
        return jsonify({'success': False, 'message': 'Bạn đã đánh giá sản phẩm này rồi!'}), 400
    
    # Create new review (needs admin approval)
    review = Review(
        product_id=product_id,
        user_id=current_user.id,
        rating=rating,
        comment=comment
    )
    
    db.session.add(review)
    db.session.commit()
    
    return jsonify({
        'success': True, 
        'message': 'Đánh giá của bạn đã được gửi, vui lòng chờ quản trị viên duyệt!',
        'review': {
            'id': review.id,
            'rating': review.rating,
            'comment': review.comment,
            'author': current_user.username,
            'created_at': review.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
    })

@bp.route('/api/cart/update', methods=['POST'])
def update_cart_api():
    from flask import session  # Import session here
    product_id = int(request.form.get('product_id', 0))
    quantity = int(request.form.get('quantity', 0))
    
    if quantity <= 0:
        # Remove from cart
        cart = session.get('cart', [])
        cart = [item for item in cart if item['product_id'] != product_id]
        session['cart'] = cart
        return jsonify({'success': True, 'message': 'Sản phẩm đã được xóa khỏi giỏ hàng'})
    
    product = Product.query.get_or_404(product_id)
    
    if quantity > product.stock_quantity:
        return jsonify({'success': False, 'message': f'Chỉ còn {product.stock_quantity} sản phẩm trong kho!'}), 400
    
    cart = session.get('cart', [])
    
    # Update quantity
    item_found = False
    for item in cart:
        if item['product_id'] == product_id:
            item['quantity'] = quantity
            item_found = True
            break
    
    if not item_found:
        cart.append({'product_id': product_id, 'quantity': quantity})
    
    session['cart'] = cart
    
    # Calculate totals
    item_total = product.discounted_price * quantity
    cart_total = 0
    for item in cart:
        prod = Product.query.get(item['product_id'])
        if prod:
            cart_total += prod.discounted_price * item['quantity']
    
    return jsonify({
        'success': True,
        'message': 'Giỏ hàng đã được cập nhật',
        'item_total': item_total,
        'cart_total': cart_total,
        'new_quantity': quantity
    })

@bp.route('/api/stats')
def get_stats():
    if not current_user.is_admin:
        return jsonify({'error': 'Unauthorized'}), 403
    
    stats = {
        'total_users': User.query.count(),
        'total_products': Product.query.count(),
        'total_orders': Order.query.count(),
        'pending_orders': Order.query.filter_by(status='pending').count(),
        'total_revenue': db.session.query(db.func.sum(Order.total_amount)).filter(Order.status.in_(['confirmed', 'shipped', 'delivered'])).scalar() or 0
    }
    
    return jsonify(stats)

from flask import session
# Import session here since it's used in the update_cart_api function

@bp.route('/api/chat', methods=['POST'])
def chat():
    """AI Chatbot hỗ trợ khách hàng mua hoa"""
    data = request.get_json()
    user_message = data.get('message', '').strip()
    
    if not user_message:
        return jsonify({'error': 'Message is required'}), 400
    
    # Lấy dữ liệu sản phẩm
    products = Product.query.filter_by(is_active=True).all()
    categories = Category.query.all()
    
    # Chuẩn bị context dữ liệu
    product_context = ""
    for p in products[:15]:  # Giới hạn 15 sản phẩm
        product_context += f"{p.name} - {p.price:,}₫ - {p.category_obj.name if p.category_obj else 'Không phân loại'}\n"
    
    category_context = ""
    for c in categories:
        category_context += f"{c.name}: {c.description}\n"
    
    # Prompt hệ thống
    system_prompt = f"""
Bạn là trợ lý tư vấn bán hoa chuyên nghiệp của Cửa Hàng Hoa Tươi.

Thông tin cửa hàng:
- Chuyên bán các loại hoa tươi như: hoa hồng, hoa ly, hoa cúc, hoa lan, hoa hướng dương
- Giá cả phải chăng, chất lượng tốt
- Giao hàng nhanh chóng

Dữ liệu sản phẩm hiện có:
{product_context}

Danh mục hoa:
{category_context}

Hãy tư vấn nhiệt tình, chỉ trả lời về hoa và sản phẩm của shop. Nếu khách hỏi thông tin không liên quan, hãy nhẹ nhàng chuyển hướng về chủ đề hoa.
"""
    
    # Nếu có OpenAI API
    if OPENAI_AVAILABLE and client:
        try:
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=300,
                temperature=0.7
            )
            reply = response.choices[0].message.content
        except Exception as e:
            # Fallback nếu có lỗi
            reply = get_simple_response(user_message, products, categories)
    else:
        # Phản hồi đơn giản nếu không có API
        reply = get_simple_response(user_message, products, categories)
    
    return jsonify({
        'message': reply,
        'user_message': user_message
    })

@bp.route('/api/chat/clear', methods=['POST'])
def clear_chat_session():
    """Clear current chat session"""
    from flask import session
    # Clear any chat-related session data
    if 'chat_context' in session:
        del session['chat_context']
    if 'chat_session_id' in session:
        del session['chat_session_id']
    if 'chat_started_at' in session:
        del session['chat_started_at']
    
    return jsonify({'success': True, 'message': 'Chat session cleared'})


def get_simple_response(message, products, categories):
    """Phản hồi đơn giản dựa trên từ khóa"""
    message = message.lower().strip()
    
    # Danh sách từ khóa
    flower_keywords = ['hoa hồng', 'hoa ly', 'hoa cúc', 'hoa lan', 'hướng dương']
    price_keywords = ['giá', 'bao nhiêu', 'tiền']
    occasion_keywords = ['sinh nhật', 'khai trương', 'cưới', 'tình yêu', '8/3', 'valentine']
    color_keywords = ['đỏ', 'hồng', 'trắng', 'vàng', 'tím', 'xanh']
    
    # Xử lý theo màu sắc
    for color in color_keywords:
        if color in message:
            color_products = []
            for product in products:
                if color in product.name.lower() or color in product.description.lower():
                    color_products.append(product)
            
            if color_products:
                response = f"Hoa màu {color} có các mẫu sau:\n"
                for i, product in enumerate(color_products[:5], 1):
                    response += f"{i}. {product.name} - {product.price:,}₫ (còn {product.stock_quantity} sản phẩm)\n"
                return response
            else:
                return f"Hiện tại chúng tôi chưa có hoa màu {color}. Bạn có thể chọn các màu khác như đỏ, hồng, trắng, vàng."
    
    # Phân tích tin nhắn
    if any(keyword in message for keyword in ['giờ', 'mở cửa', 'đóng cửa', 'thời gian']):
        return "Cửa hàng mở cửa từ 8h sáng đến 22h tối mỗi ngày. Bạn có thể đặt hàng online 24/7 nhé!"
    
    if any(keyword in message for keyword in ['giao', 'ship', 'vận chuyển']):
        return "Chúng tôi có dịch vụ giao hoa tận nơi trong vòng 2 giờ. Miễn phí vận chuyển cho đơn hàng trên 500,000₫ trong nội thành."
    
    if any(keyword in message for keyword in ['đổi', 'trả', 'hư', 'hỏng']):
        return "Nếu hoa bị hư hỏng hoặc không đúng như mô tả, bạn có thể đổi trả trong vòng 24 giờ. Hãy liên hệ hotline để được hỗ trợ."
    
    if any(keyword in message for keyword in price_keywords):
        if any(keyword in message for keyword in ['dưới', 'nhỏ hơn', 'rẻ', 'tiết kiệm']):
            affordable = [p for p in products if p.price <= 300000]
            if affordable:
                names = ', '.join([p.name for p in affordable[:3]])
                return f"Các mẫu hoa dưới 300,000₫ gồm: {names}. Bạn muốn chọn mẫu nào?"
        
        if any(keyword in message for keyword in ['trên', 'nhiều hơn', 'cao cấp']):
            expensive = [p for p in products if p.price >= 500000]
            if expensive:
                names = ', '.join([f"{p.name} ({p.price:,}₫)" for p in expensive[:3]])
                return f"Các mẫu hoa cao cấp trên 500,000₫: {names}"
    
    # Xử lý theo dịp
    if any(keyword in message for keyword in ['sinh nhật']):
        birthday_flowers = [p for p in products if 'hồng' in p.name.lower() or 'hướng dương' in p.name.lower()]
        if birthday_flowers:
            names = ', '.join([f"{p.name} ({p.price:,}₫)" for p in birthday_flowers[:3]])
            return f"Dành cho sinh nhật, bạn có thể chọn: {names}. Hoa hồng thể hiện tình yêu, hoa hướng dương mang năng lượng tích cực."
    
    if any(keyword in message for keyword in ['8/3', 'phụ nữ']):
        women_flowers = [p for p in products if 'hồng' in p.name.lower() or 'hướng dương' in p.name.lower()]
        if women_flowers:
            names = ', '.join([f"{p.name} ({p.price:,}₫)" for p in women_flowers[:3]])
            return f"Dành cho ngày 8/3, mình gợi ý: {names}. Hoa hồng và hướng dương thể hiện sự yêu thương và trân trọng."
    
    if any(keyword in message for keyword in ['valentine', 'tình nhân']):
        valentine_flowers = [p for p in products if 'hồng' in p.name.lower()]
        if valentine_flowers:
            names = ', '.join([f"{p.name} ({p.price:,}₫)" for p in valentine_flowers[:3]])
            return f"Dành cho Valentine, hoa hồng đỏ là lựa chọn hoàn hảo: {names}. Thể hiện tình yêu nồng nàn."
    
    # Tìm sản phẩm theo tên
    for product in products:
        if product.name.lower() in message or message in product.name.lower():
            return f"{product.name} có giá {product.price:,}₫. {product.description[:100]}... (còn {product.stock_quantity} sản phẩm)"
    
    # Mặc định
    return "Cảm ơn câu hỏi của bạn! Bạn cần tư vấn về loại hoa nào? Hoặc có thể cho mình biết dịp tặng (sinh nhật, khai trương, v.v.) để mình tư vấn phù hợp hơn nhé!"