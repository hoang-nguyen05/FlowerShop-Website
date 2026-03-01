from .database_api import DatabaseAPI
from datetime import datetime

class RecommendationEngine:
    """Intelligent product recommendation system"""
    
    OCCASION_RECOMMENDATIONS = {
        'sinh nhật': {
            'primary': ['hoa hồng', 'hướng dương'],
            'secondary': ['hoa ly', 'hoa cúc'],
            'budget_ranges': {
                'low': (100000, 300000),      # 100k - 300k
                'medium': (300000, 600000),   # 300k - 600k
                'high': (600000, 1000000)     # 600k - 1M
            }
        },
        'valentine': {
            'primary': ['hoa hồng đỏ', 'hoa hồng hồng'],
            'secondary': ['hoa ly đỏ', 'hướng dương'],
            'budget_ranges': {
                'low': (200000, 400000),
                'medium': (400000, 800000),
                'high': (800000, 1500000)
            }
        },
        '8/3': {
            'primary': ['hoa hồng', 'hướng dương', 'hoa cúc'],
            'secondary': ['hoa ly', 'hoa lan'],
            'budget_ranges': {
                'low': (150000, 350000),
                'medium': (350000, 700000),
                'high': (700000, 1200000)
            }
        },
        'khai trương': {
            'primary': ['hướng dương', 'hoa cúc đại đóa'],
            'secondary': ['hoa ly', 'hoa hồng trắng'],
            'budget_ranges': {
                'low': (200000, 500000),
                'medium': (500000, 1000000),
                'high': (1000000, 2000000)
            }
        },
        'cưới': {
            'primary': ['hoa hồng trắng', 'hoa lan', 'hoa ly trắng'],
            'secondary': ['hoa cúc', 'hướng dương'],
            'budget_ranges': {
                'low': (300000, 600000),
                'medium': (600000, 1200000),
                'high': (1200000, 2500000)
            }
        },
        'tình yêu': {
            'primary': ['hoa hồng đỏ', 'hoa hồng hồng'],
            'secondary': ['hướng dương', 'hoa ly'],
            'budget_ranges': {
                'low': (150000, 350000),
                'medium': (350000, 700000),
                'high': (700000, 1500000)
            }
        }
    }
    
    COLOR_PREFERENCES = {
        'đỏ': ['hoa hồng đỏ', 'hoa ly đỏ', 'hướng dương'],
        'hồng': ['hoa hồng hồng', 'hoa cúc hồng', 'hoa lan tím'],
        'trắng': ['hoa hồng trắng', 'hoa ly trắng', 'hoa cúc trắng'],
        'vàng': ['hướng dương', 'hoa cúc vàng', 'hoa ly vàng'],
        'tím': ['hoa lan tím', 'hoa cúc tím', 'hoa hồng tím']
    }
    
    @staticmethod
    def get_recommendations(user_preferences, intent_data=None, limit=5):
        """Get personalized product recommendations"""
        recommendations = []
        
        # Get user preferences
        budget = user_preferences.get('budget_range')
        occasions = user_preferences.get('preferred_occasions', [])
        colors = user_preferences.get('favorite_colors', [])
        categories = user_preferences.get('preferred_categories', [])
        
        # If we have specific intent data, use it
        if intent_data:
            if intent_data.get('occasion'):
                occasions = [intent_data['occasion']]
            if intent_data.get('colors'):
                colors = intent_data['colors']
            if intent_data.get('budget'):
                budget = intent_data['budget']
        
        # Get occasion-based recommendations
        occasion_products = []
        for occasion in occasions:
            if occasion in RecommendationEngine.OCCASION_RECOMMENDATIONS:
                rec_data = RecommendationEngine.OCCASION_RECOMMENDATIONS[occasion]
                # Get products for primary categories
                for category in rec_data['primary']:
                    products = DatabaseAPI.get_products_by_category(category, limit=3)
                    occasion_products.extend(products)
                
                # Filter by budget if specified
                if budget:
                    min_price, max_price = RecommendationEngine._get_budget_range(occasion, budget)
                    budget_filtered = [p for p in occasion_products 
                                     if min_price <= p.price <= max_price]
                    if budget_filtered:
                        occasion_products = budget_filtered
        
        # Get color-based recommendations
        color_products = []
        for color in colors:
            if color in RecommendationEngine.COLOR_PREFERENCES:
                for category in RecommendationEngine.COLOR_PREFERENCES[color]:
                    products = DatabaseAPI.get_products_by_category(category, limit=2)
                    color_products.extend(products)
        
        # Combine recommendations with scoring
        all_products = {}
        
        # Score occasion products (highest priority)
        for product in occasion_products:
            if product.id not in all_products:
                all_products[product.id] = {'product': product, 'score': 0}
            all_products[product.id]['score'] += 3
        
        # Score color products
        for product in color_products:
            if product.id not in all_products:
                all_products[product.id] = {'product': product, 'score': 0}
            all_products[product.id]['score'] += 2
        
        # Add some general popular products
        popular_products = DatabaseAPI.search_products(limit=10)
        for product in popular_products:
            if product.id not in all_products:
                all_products[product.id] = {'product': product, 'score': 0}
            # Boost products with good reviews
            all_products[product.id]['score'] += 1
        
        # Sort by score and return top recommendations
        sorted_products = sorted(all_products.values(), 
                              key=lambda x: x['score'], reverse=True)
        
        return [item['product'] for item in sorted_products[:limit]]
    
    @staticmethod
    def _get_budget_range(occasion, budget_preference):
        """Get budget range for specific occasion"""
        if occasion in RecommendationEngine.OCCASION_RECOMMENDATIONS:
            ranges = RecommendationEngine.OCCASION_RECOMMENDATIONS[occasion]['budget_ranges']
            
            if 'dưới' in str(budget_preference) or 'nhỏ hơn' in str(budget_preference):
                return ranges['low']
            elif 'trên' in str(budget_preference) or 'nhiều hơn' in str(budget_preference):
                return ranges['high']
            else:
                # Try to extract numeric value
                import re
                numbers = re.findall(r'\d+', str(budget_preference))
                if numbers:
                    amount = int(numbers[0])
                    if amount <= ranges['low'][1]:
                        return ranges['low']
                    elif amount <= ranges['medium'][1]:
                        return ranges['medium']
                    else:
                        return ranges['high']
        
        # Default ranges
        return (100000, 1000000)
    
    @staticmethod
    def get_personalized_message(user_preferences, recommendations):
        """Generate personalized recommendation message"""
        if not recommendations:
            return "Hiện tại mình chưa có sản phẩm phù hợp với sở thích của bạn. Bạn có thể cho mình biết thêm về sở thích hoặc ngân sách không?"
        
        message_parts = ["Dựa trên sở thích của bạn, mình gợi ý những mẫu hoa sau:\n\n"]
        
        # Add personalization based on preferences
        occasions = user_preferences.get('preferred_occasions', [])
        colors = user_preferences.get('favorite_colors', [])
        budget = user_preferences.get('budget_range')
        
        if occasions:
            message_parts[0] = f"Dành cho dịp {', '.join(occasions)}, mình gợi ý:\n\n"
        
        if colors:
            message_parts.insert(0, f"Với sở thích màu {', '.join(colors)}, ")
        
        # Add budget context
        if budget:
            message_parts.append(f"\n(Phù hợp với mức giá {budget} mà bạn quan tâm)")
        
        # Add product list
        for i, product in enumerate(recommendations[:3], 1):
            message_parts.append(f"{i}. {product.name} - {product.price:,.0f}₫")
            if product.stock_quantity > 0:
                message_parts.append(f" (còn {product.stock_quantity} sản phẩm)")
            message_parts.append("\n")
        
        message_parts.append("\nBạn thích mẫu nào? Mình có thể tư vấn thêm chi tiết!")
        
        return "".join(message_parts)
    
    @staticmethod
    def get_alternative_recommendations(original_query, limit=3):
        """Get alternative recommendations when no exact matches found"""
        # Try broader categories
        broad_categories = ['hoa hồng', 'hoa cúc', 'hướng dương']
        alternatives = []
        
        for category in broad_categories:
            products = DatabaseAPI.get_products_by_category(category, limit=2)
            alternatives.extend(products)
        
        # Remove duplicates and limit results
        seen_ids = set()
        unique_products = []
        for product in alternatives:
            if product.id not in seen_ids and len(unique_products) < limit:
                unique_products.append(product)
                seen_ids.add(product.id)
        
        return unique_products
    
    @staticmethod
    def get_seasonal_recommendations(season=None, limit=5):
        """Get seasonal flower recommendations"""
        if not season:
            # Determine current season
            current_month = datetime.now().month
            if current_month in [12, 1, 2]:
                season = 'winter'
            elif current_month in [3, 4, 5]:
                season = 'spring'
            elif current_month in [6, 7, 8]:
                season = 'summer'
            else:
                season = 'autumn'
        
        seasonal_products = {
            'spring': ['hoa hồng', 'hoa cúc', 'hoa ly'],
            'summer': ['hướng dương', 'hoa lan', 'hoa cúc đại đóa'],
            'autumn': ['hoa cúc', 'hoa ly', 'hoa hồng'],
            'winter': ['hoa lan', 'hoa ly', 'hướng dương']
        }
        
        recommendations = []
        if season in seasonal_products:
            for category in seasonal_products[season]:
                products = DatabaseAPI.get_products_by_category(category, limit=2)
                recommendations.extend(products)
        
        return recommendations[:limit]