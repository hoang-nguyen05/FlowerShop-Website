import re
from difflib import SequenceMatcher

class VietnameseNLP:
    """Vietnamese Natural Language Processing for chatbot"""
    
    # Vietnamese spelling correction mappings
    VIETNAMESE_CORRECTIONS = {
        'hoa hong': 'hoa hồng',
        'hoa cuc': 'hoa cúc',
        'hoa lan': 'hoa lan',
        'hoa ly': 'hoa ly',
        'huong duong': 'hướng dương',
        'sinh nhat': 'sinh nhật',
        'khai truong': 'khai trương',
        'le tinh nhan': 'lễ tình nhân',
        'gia re': 'giá rẻ',
        'gia thap': 'giá thấp',
        'dep nhat': 'đẹp nhất',
        'tot nhat': 'tốt nhất',
        'chat luong': 'chất lượng',
        'giao hang': 'giao hàng',
        'mien phi': 'miễn phí',
        'van chuyen': 'vận chuyển'
    }
    
    # Intent patterns
    INTENT_PATTERNS = {
        'greeting': [
            r'chào|xin chào|hello|hi|hế lô|hế lu',
            r'bạn ơi|ơi|ơi bạn'
        ],
        'product_inquiry': [
            r'có\s+(.+?)\s+không',
            r'có\s+(.+?)\s+ko',
            r'có\s+(.+?)\s+hong',
            r'có\s+(.+?)\s+khong',
            r'tôi muốn mua\s+(.+)',
            r'tôi cần\s+(.+)',
            r'giới thiệu\s+(.+)',
            r'tìm\s+(.+)',
            r'có bán\s+(.+)'
        ],
        'price_inquiry': [
            r'giá\s+(.+?)\s+bao nhiêu',
            r'bao nhiêu tiền\s+(.+)',
            r'giá\s+(.+)',
            r'(.+?)\s+giá bao nhiêu',
            r'giá\s+(.+?)\s+dưới',
            r'giá\s+(.+?)\s+trên'
        ],
        'occasion_inquiry': [
            r'hoa\s+(.+?)\s+(sinh nhật|khai trương|cưới|8/3|valentine)',
            r'(sinh nhật|khai trương|cưới|8/3|valentine)\s+(.+?)\s+gì',
            r'hoa\s+(.+?)\s+cho\s+(.+?)\s+(.+?)'
        ],
        'availability': [
            r'còn không',
            r'còn hàng không',
            r'hết chưa',
            r'hết hàng chưa',
            r'có sẵn không'
        ],
        'delivery': [
            r'giao hàng',
            r'vận chuyển',
            r'giao tới',
            r'thời gian giao',
            r'bao lâu thì giao'
        ],
        'recommendation': [
            r'gợi ý',
            r'de nhat',
            r'tốt nhất',
            r'nên mua',
            r'chọn gì'
        ]
    }
    
    @staticmethod
    def correct_spelling(text):
        """Correct common Vietnamese spelling errors"""
        text = text.lower().strip()
        
        # Apply corrections
        for wrong, correct in VietnameseNLP.VIETNAMESE_CORRECTIONS.items():
            text = text.replace(wrong, correct)
        
        return text
    
    @staticmethod
    def detect_intent(message):
        """Detect user intent from message"""
        message = VietnameseNLP.correct_spelling(message.lower())
        
        intents = {}
        
        for intent_type, patterns in VietnameseNLP.INTENT_PATTERNS.items():
            matches = []
            for pattern in patterns:
                match = re.search(pattern, message, re.IGNORECASE)
                if match:
                    matches.append(match.groups())
            if matches:
                intents[intent_type] = matches
        
        return intents
    
    @staticmethod
    def extract_entities(message):
        """Extract key entities from message"""
        message = VietnameseNLP.correct_spelling(message.lower())
        
        entities = {
            'products': [],
            'prices': [],
            'colors': [],
            'occasions': [],
            'quantities': []
        }
        
        # Extract product names
        flower_types = ['hồng', 'cúc', 'lan', 'ly', 'hướng dương', 'cẩm chướng', 'mai', 'đào']
        for flower in flower_types:
            if flower in message:
                entities['products'].append(flower)
        
        # Extract price information
        price_patterns = [
            r'(\d+(?:\.\d+)?)\s*(nghìn|k|ngàn)',
            r'(\d+(?:\.\d+)?)\s*(triệu|tr)',
            r'dưới\s*(\d+)',
            r'trên\s*(\d+)',
            r'giá\s*(\d+)'
        ]
        
        for pattern in price_patterns:
            matches = re.findall(pattern, message, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    # Handle thousand/million conversions
                    value = match[0]
                    unit = match[1].lower() if len(match) > 1 else ''
                    if 'nghìn' in unit or 'k' in unit or 'ngàn' in unit:
                        entities['prices'].append(float(value) * 1000)
                    elif 'triệu' in unit or 'tr' in unit:
                        entities['prices'].append(float(value) * 1000000)
                    else:
                        entities['prices'].append(float(value))
                else:
                    entities['prices'].append(float(match))
        
        # Extract colors
        colors = ['đỏ', 'hồng', 'trắng', 'vàng', 'tím', 'xanh', 'cam']
        for color in colors:
            if color in message:
                entities['colors'].append(color)
        
        # Extract occasions
        occasions = {
            'sinh nhật': ['sinh nhật', 'birthday'],
            'valentine': ['valentine', 'lễ tình nhân', 'ngày tình yêu'],
            '8/3': ['8/3', 'phụ nữ', 'quốc tế phụ nữ'],
            'khai trương': ['khai trương', 'mở cửa', 'startup', 'khởi nghiệp'],
            'cưới': ['cưới', 'kết hôn', 'wedding', 'hôn lễ'],
            'tình yêu': ['tình yêu', 'yêu', 'love', 'thương']
        }
        
        for occasion, keywords in occasions.items():
            if any(keyword in message for keyword in keywords):
                entities['occasions'].append(occasion)
        
        # Extract quantities
        quantity_patterns = [r'(\d+)\s+(bó|giỏ|lẵng)', r'(\d+)\s+cành']
        for pattern in quantity_patterns:
            matches = re.findall(pattern, message)
            for match in matches:
                if isinstance(match, tuple):
                    entities['quantities'].append(int(match[0]))
                else:
                    entities['quantities'].append(int(match))
        
        return entities
    
    @staticmethod
    def fuzzy_match(text1, text2, threshold=0.6):
        """Fuzzy string matching for Vietnamese text"""
        similarity = SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
        return similarity >= threshold
    
    @staticmethod
    def normalize_vietnamese_text(text):
        """Normalize Vietnamese text for better matching"""
        # Remove diacritics for basic matching (optional)
        # This is a simplified version - full implementation would require 
        # proper Vietnamese text normalization library
        return text.lower().strip()
    
    @staticmethod
    def handle_vague_queries(message):
        """Handle vague or unclear queries"""
        message = message.lower().strip()
        
        vague_responses = {
            r'.*hoa.*đẹp.*giá.*rẻ.*': "Bạn muốn tìm hoa nào đẹp và giá rẻ? Mình có thể gợi ý theo dịp tặng như sinh nhật, khai trương, hay theo ngân sách cụ thể của bạn.",
            r'.*hoa.*tặng.*ny.*': "Bạn muốn tặng ny hoa gì vậy? Mình gợi ý hoa hồng đỏ thể hiện tình yêu, hoặc hoa hướng dương mang năng lượng tích cực nhé!",
            r'.*mua.*hoa.*ở.*đâu.*': "Bạn có thể mua hoa trực tiếp tại cửa hàng của chúng tôi, hoặc đặt hàng online qua website. Chúng tôi giao hàng tận nơi trong vòng 2 giờ!",
            r'.*giá.*ship.*': "Phí ship miễn phí cho đơn hàng trên 500,000₫ trong nội thành. Dưới 500k thì phí ship là 30,000₫.",
            r'.*giao.*nhanh.*': "Chúng tôi có dịch vụ giao hàng nhanh trong 2 giờ cho nội thành. Bạn cần giao gấp không?",
            r'.*hoa.*ý nghĩa.*': "Mỗi loại hoa đều có ý nghĩa riêng: hoa hồng tượng trưng cho tình yêu, hoa ly cho sự thuần khiết, hoa hướng dương mang năng lượng tích cực..."
        }
        
        for pattern, response in vague_responses.items():
            if re.match(pattern, message):
                return response
        
        return None  # No specific vague query pattern matched
    
    @staticmethod
    def generate_natural_response(intent_data, entities, context_summary=""):
        """Generate natural Vietnamese response based on intent and entities"""
        response_parts = []
        
        # Add context awareness
        if context_summary:
            response_parts.append(f"Như cuộc trò chuyện trước của mình, {context_summary.lower()}")
        
        # Handle different intents
        if 'greeting' in intent_data:
            response_parts.append("Chào bạn! Mình là trợ lý tư vấn hoa. Bạn cần giúp gì hôm nay?")
        
        if 'product_inquiry' in intent_data:
            products = entities.get('products', [])
            if products:
                response_parts.append(f"Bạn hỏi về hoa {', '.join(products)}. Mình có thể giới thiệu một số mẫu đẹp:")
            else:
                response_parts.append("Bạn muốn tìm hiểu về loại hoa nào vậy?")
        
        if 'price_inquiry' in intent_data:
            prices = entities.get('prices', [])
            if prices:
                min_price = min(prices)
                max_price = max(prices)
                response_parts.append(f"Mình thấy bạn quan tâm đến mức giá khoảng {min_price:,.0f} - {max_price:,.0f}₫.")
        
        if 'occasion_inquiry' in intent_data:
            occasions = entities.get('occasions', [])
            if occasions:
                response_parts.append(f"Cho dịp {', '.join(occasions)}, mình có thể gợi ý một số mẫu hoa phù hợp.")
        
        # Add default helpful prompt if no specific intent
        if not response_parts:
            response_parts.append("Bạn cần tư vấn về loại hoa nào? Hoặc có thể cho mình biết dịp tặng để mình gợi ý phù hợp hơn nhé!")
        
        return " ".join(response_parts)