from .context import ConversationContext
from .database_api import DatabaseAPI
from .nlp_vietnamese import VietnameseNLP
from .recommendations import RecommendationEngine
from ..models import Product, Category
from .. import db
import os
import json

# OpenAI Integration
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = bool(os.environ.get('OPENAI_API_KEY'))
    client = OpenAI(api_key=os.environ.get('OPENAI_API_KEY', '')) if os.environ.get('OPENAI_API_KEY') else None
except ImportError:
    OPENAI_AVAILABLE = False
    client = None

class AdvancedChatbot:
    """Advanced AI Chatbot with contextual understanding and intelligent recommendations"""
    
    def __init__(self):
        self.context_manager = ConversationContext()
        self.db_api = DatabaseAPI()
        self.nlp = VietnameseNLP()
        self.recommender = RecommendationEngine()
    
    def process_message(self, user_message):
        """Process user message and generate intelligent response"""
        try:
            # Correct spelling and extract information
            corrected_message = self.nlp.correct_spelling(user_message)
            entities = self.nlp.extract_entities(corrected_message)
            intent_data = self.nlp.detect_intent(corrected_message)
            
            # Handle vague queries first
            vague_response = self.nlp.handle_vague_queries(corrected_message)
            if vague_response:
                return self._format_response(vague_response, intent_data, entities)
            
            # Get conversation context
            context_summary = self.context_manager.get_context_summary()
            user_preferences = self.context_manager.get_user_preferences()
            
            # Generate AI response
            if OPENAI_AVAILABLE and client:
                ai_response = self._get_openai_response(
                    corrected_message, 
                    entities, 
                    intent_data, 
                    context_summary, 
                    user_preferences
                )
            else:
                ai_response = self._get_rule_based_response(
                    corrected_message, 
                    entities, 
                    intent_data, 
                    user_preferences
                )
            
            # Update context
            self.context_manager.update_context(
                user_message=corrected_message,
                bot_response=ai_response,
                intent_data=self._extract_intent_data(intent_data, entities)
            )
            
            return self._format_response(ai_response, intent_data, entities)
            
        except Exception as e:
            # Fallback response for errors
            error_response = "Xin lỗi, hiện tại mình đang gặp sự cố kỹ thuật. Bạn vui lòng thử lại sau hoặc liên hệ hotline để được hỗ trợ nhé!"
            return self._format_response(error_response, {}, {})
    
    def _get_openai_response(self, message, entities, intent_data, context_summary, user_preferences):
        """Get response using OpenAI GPT"""
        try:
            # Get current product data
            products = Product.query.filter_by(is_active=True).all()
            categories = Category.query.filter_by(is_active=True).all()
            
            # Create product context
            product_context = self._create_product_context(products, categories)
            
            # Create system prompt
            system_prompt = self._create_system_prompt(
                product_context, 
                context_summary, 
                user_preferences
            )
            
            # Define functions for GPT to call
            functions = self._define_functions()
            
            # Call OpenAI API
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message}
                ],
                functions=functions,
                function_call="auto",
                max_tokens=500,
                temperature=0.7
            )
            
            # Handle function calls
            message_content = response.choices[0].message
            
            if message_content.function_call:
                function_name = message_content.function_call.name
                function_args = json.loads(message_content.function_call.arguments)
                function_result = self._execute_function(function_name, function_args)
                
                # Get final response with function result
                final_response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message},
                        message_content,
                        {"role": "function", "name": function_name, "content": function_result}
                    ],
                    max_tokens=300,
                    temperature=0.7
                )
                
                return final_response.choices[0].message.content
            else:
                return message_content.content
                
        except Exception as e:
            # Fallback to rule-based response
            return self._get_rule_based_response(message, entities, intent_data, user_preferences)
    
    def _get_rule_based_response(self, message, entities, intent_data, user_preferences):
        """Get response using rule-based logic"""
        # Check for specific intents
        if 'greeting' in intent_data:
            return "Chào bạn! Mình là trợ lý tư vấn hoa. Bạn cần giúp gì hôm nay?"
        
        if 'product_inquiry' in intent_data:
            return self._handle_product_inquiry(entities, user_preferences)
        
        if 'price_inquiry' in intent_data:
            return self._handle_price_inquiry(entities, user_preferences)
        
        if 'occasion_inquiry' in intent_data:
            return self._handle_occasion_inquiry(entities, user_preferences)
        
        if 'availability' in intent_data:
            return self._handle_availability_check(entities)
        
        if 'delivery' in intent_data:
            return "Chúng tôi có dịch vụ giao hàng tận nơi trong vòng 2 giờ. Miễn phí vận chuyển cho đơn hàng trên 500,000₫ trong nội thành. Bạn cần giao gấp không?"
        
        if 'recommendation' in intent_data:
            return self._handle_recommendations(user_preferences)
        
        # Default response with personalization
        return self.nlp.generate_natural_response(intent_data, entities, "")
    
    def _handle_product_inquiry(self, entities, user_preferences):
        """Handle product inquiry requests"""
        products_mentioned = entities.get('products', [])
        
        if products_mentioned:
            # Search for specific products
            search_results = []
            for product_name in products_mentioned:
                products = self.db_api.search_products(query=product_name, limit=3)
                search_results.extend(products)
            
            if search_results:
                return self.db_api.format_product_list(search_results)
            else:
                # Get recommendations based on mentioned products
                recommendations = self.recommender.get_recommendations(
                    user_preferences, 
                    {'categories': products_mentioned}
                )
                return self.recommender.get_personalized_message(user_preferences, recommendations)
        else:
            # General product inquiry
            recommendations = self.recommender.get_recommendations(user_preferences)
            return self.recommender.get_personalized_message(user_preferences, recommendations)
    
    def _handle_price_inquiry(self, entities, user_preferences):
        """Handle price-related inquiries"""
        prices = entities.get('prices', [])
        
        if prices:
            min_price = min(prices)
            max_price = max(prices)
            
            # Get products in price range
            products = self.db_api.get_products_by_budget(min_price, max_price, limit=5)
            
            if products:
                response = f"Các mẫu hoa trong tầm giá {min_price:,.0f} - {max_price:,.0f}₫:\n\n"
                response += self.db_api.format_product_list(products)
                return response
            else:
                # Suggest alternatives
                alternatives = self.recommender.get_alternative_recommendations(f"giá {min_price}-{max_price}")
                if alternatives:
                    response = f"Hiện tại không có sản phẩm chính xác trong tầm giá {min_price:,.0f} - {max_price:,.0f}₫, mình gợi ý một số mẫu thay thế:\n\n"
                    response += self.db_api.format_product_list(alternatives)
                    return response
        
        return "Bạn muốn tìm hoa với mức giá bao nhiêu vậy? Mình có thể gợi ý theo các mức: dưới 300k, 300k-600k, hoặc trên 600k."
    
    def _handle_occasion_inquiry(self, entities, user_preferences):
        """Handle occasion-based inquiries"""
        occasions = entities.get('occasions', [])
        
        if occasions:
            occasion = occasions[0]  # Take first occasion
            products = self.db_api.get_products_by_occasion(occasion, limit=5)
            
            if products:
                response = f"Dành cho dịp {occasion}, mình gợi ý các mẫu hoa sau:\n\n"
                response += self.db_api.format_product_list(products)
                return response
            else:
                # Use recommendation engine
                recommendations = self.recommender.get_recommendations(
                    user_preferences, 
                    {'occasion': occasion}
                )
                return self.recommender.get_personalized_message(user_preferences, recommendations)
        
        return "Bạn muốn tặng hoa cho dịp gì vậy? (sinh nhật, Valentine, 8/3, khai trương, cưới...)"
    
    def _handle_availability_check(self, entities):
        """Handle product availability inquiries"""
        # This would typically check real-time inventory
        return "Hiện tại cửa hàng chúng tôi có đầy đủ các loại hoa tươi. Bạn muốn tìm hiểu về loại hoa nào cụ thể?"
    
    def _handle_recommendations(self, user_preferences):
        """Handle recommendation requests"""
        recommendations = self.recommender.get_recommendations(user_preferences)
        return self.recommender.get_personalized_message(user_preferences, recommendations)
    
    def _create_product_context(self, products, categories):
        """Create context string with current product data"""
        context = "Sản phẩm hiện có:\n"
        for product in products[:20]:  # Limit to 20 products
            context += f"- {product.name}: {product.price:,.0f}₫ (còn {product.stock_quantity} sản phẩm)\n"
        
        context += "\nDanh mục:\n"
        for category in categories:
            context += f"- {category.name}: {category.description}\n"
        
        return context
    
    def _create_system_prompt(self, product_context, context_summary, user_preferences):
        """Create system prompt for AI"""
        prompt = f"""
Bạn là trợ lý tư vấn bán hoa chuyên nghiệp của Cửa Hàng Hoa Tươi, tên là "Hoa Trợ Lý".

Thông tin quan trọng:
- Luôn nói bằng tiếng Việt, tự nhiên và thân thiện
- Luôn giữ thái độ tích cực, nhiệt tình
- Trả lời ngắn gọn, rõ ràng, không dài dòng
- Khi không chắc chắn, hãy hỏi lại để hiểu rõ nhu cầu khách hàng

{context_summary}

Sở thích người dùng:
{self._format_preferences(user_preferences)}

Dữ liệu sản phẩm:
{product_context}

Nhiệm vụ của bạn:
1. Tư vấn chọn hoa phù hợp theo dịp, ngân sách, màu sắc
2. Cung cấp thông tin giá cả, tồn kho chính xác
3. Gợi ý sản phẩm thay thế khi cần thiết
4. Hỗ trợ đặt hàng và thông tin giao hàng
5. Trả lời các câu hỏi thường gặp

Hãy luôn kết thúc mỗi câu trả lời bằng cách hỏi tiếp để hiểu rõ nhu cầu của khách hàng.
"""
        return prompt
    
    def _define_functions(self):
        """Define available functions for AI to call"""
        return [
            {
                "name": "search_products",
                "description": "Tìm kiếm sản phẩm hoa theo tên, danh mục, hoặc mô tả",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Từ khóa tìm kiếm"},
                        "category": {"type": "string", "description": "Tên danh mục"},
                        "max_price": {"type": "number", "description": "Giá tối đa"},
                        "min_price": {"type": "number", "description": "Giá tối thiểu"}
                    }
                }
            },
            {
                "name": "get_product_details",
                "description": "Lấy thông tin chi tiết của một sản phẩm",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "product_id": {"type": "integer", "description": "ID của sản phẩm"}
                    },
                    "required": ["product_id"]
                }
            },
            {
                "name": "get_recommendations",
                "description": "Gợi ý sản phẩm dựa trên sở thích và dịp tặng",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "occasion": {"type": "string", "description": "Dịp tặng (sinh nhật, valentine, 8/3, khai trương, cưới)"},
                        "budget_min": {"type": "number", "description": "Ngân sách tối thiểu"},
                        "budget_max": {"type": "number", "description": "Ngân sách tối đa"},
                        "colors": {"type": "array", "items": {"type": "string"}, "description": "Màu sắc ưa thích"}
                    }
                }
            }
        ]
    
    def _execute_function(self, function_name, arguments):
        """Execute function called by AI"""
        try:
            if function_name == "search_products":
                products = self.db_api.search_products(
                    query=arguments.get('query'),
                    category_id=None,  # Would need category mapping
                    max_price=arguments.get('max_price'),
                    min_price=arguments.get('min_price'),
                    limit=5
                )
                return json.dumps([{
                    'id': p.id,
                    'name': p.name,
                    'price': p.price,
                    'stock': p.stock_quantity
                } for p in products])
            
            elif function_name == "get_product_details":
                details = self.db_api.get_product_details(arguments['product_id'])
                if details:
                    return json.dumps({
                        'name': details['product'].name,
                        'price': details['product'].price,
                        'description': details['product'].description,
                        'stock': details['product'].stock_quantity,
                        'rating': details['average_rating']
                    })
                return json.dumps({"error": "Không tìm thấy sản phẩm"})
            
            elif function_name == "get_recommendations":
                # This would be implemented to return recommendations
                return json.dumps({"message": "Gợi ý sản phẩm sẽ được cung cấp"})
                
        except Exception as e:
            return json.dumps({"error": str(e)})
        
        return json.dumps({"error": "Unknown function"})
    
    def _extract_intent_data(self, intent_data, entities):
        """Extract intent data for context storage"""
        extracted = {}
        
        if entities.get('prices'):
            extracted['budget'] = f"{min(entities['prices']):,.0f} - {max(entities['prices']):,.0f}₫"
        
        if entities.get('occasions'):
            extracted['occasion'] = entities['occasions'][0]
        
        if entities.get('colors'):
            extracted['colors'] = entities['colors']
        
        if entities.get('products'):
            extracted['categories'] = entities['products']
        
        return extracted
    
    def _format_preferences(self, preferences):
        """Format user preferences for AI prompt"""
        prefs = []
        if preferences.get('budget_range'):
            prefs.append(f"Ngân sách: {preferences['budget_range']}")
        if preferences.get('preferred_occasions'):
            prefs.append(f"Dịp tặng ưa thích: {', '.join(preferences['preferred_occasions'])}")
        if preferences.get('favorite_colors'):
            prefs.append(f"Màu sắc yêu thích: {', '.join(preferences['favorite_colors'])}")
        if preferences.get('preferred_categories'):
            prefs.append(f"Loại hoa ưa thích: {', '.join(preferences['preferred_categories'])}")
        
        return "\n".join(prefs) if prefs else "Chưa có sở thích được ghi nhận"
    
    def _format_response(self, response, intent_data, entities):
        """Format final response with additional context"""
        # Add helpful prompts based on intent
        if 'product_inquiry' in intent_data or 'recommendation' in intent_data:
            response += "\n\nBạn muốn xem chi tiết sản phẩm nào không? Hoặc cần tư vấn thêm về dịp tặng?"
        elif 'price_inquiry' in intent_data:
            response += "\n\nBạn muốn mình gợi ý thêm mẫu hoa nào trong tầm giá này không?"
        
        return response
    
    def clear_session(self):
        """Clear current conversation session"""
        self.context_manager.clear_context()