from ..models import Product, Category, Review
from .. import db
from sqlalchemy import or_, and_
import re

class DatabaseAPI:
    """Database integration for real-time product data"""
    
    @staticmethod
    def search_products(query=None, category_id=None, max_price=None, min_price=None, 
                       in_stock=True, limit=20):
        """Search products with various filters"""
        products_query = Product.query.filter_by(is_active=True)
        
        # Apply filters
        if query:
            products_query = products_query.filter(
                or_(
                    Product.name.contains(query),
                    Product.description.contains(query)
                )
            )
        
        if category_id:
            products_query = products_query.filter_by(category_id=category_id)
        
        if min_price is not None:
            products_query = products_query.filter(Product.price >= min_price)
        
        if max_price is not None:
            products_query = products_query.filter(Product.price <= max_price)
        
        if in_stock:
            products_query = products_query.filter(Product.stock_quantity > 0)
        
        return products_query.limit(limit).all()
    
    @staticmethod
    def get_product_by_id(product_id):
        """Get product by ID"""
        return Product.query.filter_by(id=product_id, is_active=True).first()
    
    @staticmethod
    def get_product_by_name(name):
        """Get product by name (fuzzy matching)"""
        # Direct match first
        product = Product.query.filter_by(name=name, is_active=True).first()
        if product:
            return product
        
        # Fuzzy matching
        products = Product.query.filter_by(is_active=True).all()
        for product in products:
            if name.lower() in product.name.lower() or product.name.lower() in name.lower():
                return product
        
        return None
    
    @staticmethod
    def get_products_by_category(category_name, limit=10):
        """Get products by category name"""
        category = Category.query.filter_by(name=category_name, is_active=True).first()
        if category:
            return Product.query.filter_by(
                category_id=category.id, 
                is_active=True
            ).limit(limit).all()
        return []
    
    @staticmethod
    def get_products_by_occasion(occasion, limit=10):
        """Get products suitable for specific occasions"""
        occasion_keywords = {
            'sinh nhật': ['hồng', 'hướng dương', 'cúc', 'ly'],
            'valentine': ['hồng', 'tình yêu', 'đỏ'],
            '8/3': ['hồng', 'hướng dương', 'màu hồng', 'màu đỏ'],
            'khai trương': ['hướng dương', 'cúc đại đóa', 'ly'],
            'cưới': ['hồng', 'lan', 'ly trắng'],
            'tình yêu': ['hồng', 'ly đỏ', 'hướng dương']
        }
        
        keywords = occasion_keywords.get(occasion.lower(), ['hồng', 'cúc'])
        products = Product.query.filter_by(is_active=True).all()
        
        # Score products based on keyword matches
        scored_products = []
        for product in products:
            score = 0
            product_text = f"{product.name} {product.description}".lower()
            
            for keyword in keywords:
                if keyword.lower() in product_text:
                    score += 1
            
            if score > 0:
                scored_products.append((product, score))
        
        # Sort by score and return top results
        scored_products.sort(key=lambda x: x[1], reverse=True)
        return [product for product, score in scored_products[:limit]]
    
    @staticmethod
    def get_products_by_budget(min_price, max_price, limit=10):
        """Get products within price range"""
        return Product.query.filter(
            Product.is_active == True,
            Product.price >= min_price,
            Product.price <= max_price
        ).order_by(Product.price).limit(limit).all()
    
    @staticmethod
    def get_product_details(product_id):
        """Get detailed product information"""
        product = DatabaseAPI.get_product_by_id(product_id)
        if not product:
            return None
        
        # Get related products
        related_products = Product.query.filter(
            Product.category_id == product.category_id,
            Product.id != product.id,
            Product.is_active == True
        ).limit(3).all()
        
        # Get reviews
        reviews = Review.query.filter_by(
            product_id=product.id, 
            is_approved=True
        ).all()
        
        # Calculate average rating
        avg_rating = 0
        if reviews:
            avg_rating = sum(review.rating for review in reviews) / len(reviews)
        
        return {
            'product': product,
            'related_products': related_products,
            'reviews': reviews,
            'average_rating': avg_rating,
            'review_count': len(reviews)
        }
    
    @staticmethod
    def get_all_categories():
        """Get all active categories"""
        return Category.query.filter_by(is_active=True).all()
    
    @staticmethod
    def get_category_by_name(name):
        """Get category by name"""
        return Category.query.filter_by(name=name, is_active=True).first()
    
    @staticmethod
    def extract_product_info(message):
        """Extract product information from user message"""
        # Extract price mentions
        price_patterns = [
            r'(\d+(?:\.\d+)?)\s*(?:nghìn|k|ngàn)',
            r'(\d+(?:\.\d+)?)\s*(?:triệu|tr)',
            r'giá\s*(?:dưới|nhỏ hơn|ít hơn)\s*(\d+(?:\.\d+)?)',
            r'giá\s*(?:trên|nhiều hơn|lớn hơn)\s*(\d+(?:\.\d+)?)'
        ]
        
        prices = []
        for pattern in price_patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    prices.extend([float(m.replace('.', '')) * 1000 if 'nghìn' in m.lower() or 'k' in m.lower() 
                                 else float(m.replace('.', '')) * 1000000 if 'triệu' in m.lower() or 'tr' in m.lower()
                                 else float(m) for m in match if m])
                else:
                    prices.append(float(match))
        
        # Extract color mentions
        colors = []
        color_keywords = ['đỏ', 'hồng', 'trắng', 'vàng', 'tím', 'xanh', 'cam']
        for color in color_keywords:
            if color in message:
                colors.append(color)
        
        # Extract occasion mentions
        occasions = []
        occasion_keywords = {
            'sinh nhật': ['sinh nhật', 'birthday'],
            'valentine': ['valentine', 'lễ tình nhân'],
            '8/3': ['8/3', 'phụ nữ', 'march 8'],
            'khai trương': ['khai trương', 'mở cửa', 'startup'],
            'cưới': ['cưới', 'kết hôn', 'wedding'],
            'tình yêu': ['tình yêu', 'yêu', 'love']
        }
        
        for occasion, keywords in occasion_keywords.items():
            if any(keyword in message.lower() for keyword in keywords):
                occasions.append(occasion)
        
        return {
            'prices': prices,
            'colors': colors,
            'occasions': occasions
        }
    
    @staticmethod
    def format_product_list(products, include_price=True, include_stock=True):
        """Format product list for chat response"""
        if not products:
            return "Hiện tại không có sản phẩm phù hợp."
        
        response = "Dưới đây là các sản phẩm phù hợp:\n\n"
        for i, product in enumerate(products[:5], 1):  # Limit to 5 products
            response += f"{i}. {product.name}"
            if include_price:
                response += f" - {product.price:,.0f}₫"
            if include_stock:
                response += f" (còn {product.stock_quantity} sản phẩm)"
            response += "\n"
        
        return response