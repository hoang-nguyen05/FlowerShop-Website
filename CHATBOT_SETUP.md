# Advanced AI Chatbot Setup Guide

## Features Implemented

### 1. **Contextual Conversation Memory**
- Remembers user preferences across multiple messages
- Tracks conversation history (last 10 interactions)
- Maintains session state for 24 hours
- Remembers: budget preferences, favorite occasions, color preferences, flower categories

### 2. **Intelligent Product Recommendations**
- **Occasion-based suggestions**: Birthday, Valentine, 8/3, Khai trương, Cưới hỏi, Tình yêu
- **Budget filtering**: Automatic price range detection and filtering
- **Color preferences**: Suggests flowers by color (đỏ, hồng, trắng, vàng, tím)
- **Personalization**: Uses browsing history and preferences

### 3. **Vietnamese NLP Processing**
- **Spelling correction**: Handles common Vietnamese typing errors
- **Intent recognition**: Understands vague queries like "hoa đẹp tặng ny giá rẻ"
- **Entity extraction**: Identifies products, prices, colors, occasions
- **Natural responses**: Generates human-like Vietnamese responses

### 4. **Real-time Database Integration**
- Fetches current product data (names, prices, stock levels)
- Dynamic inventory checking
- Real-time price updates
- Product availability status

### 5. **Staff Escalation System**
- Automatically detects when to transfer to human staff
- Triggers: complex queries, customer frustration, sensitive topics
- Staff notification system
- Admin dashboard for managing escalations

### 6. **Advanced User Interface**
- **Responsive design**: Works on desktop and mobile
- **Quick action buttons**: Pre-defined common queries
- **Suggestion sidebar**: Budget, color, and FAQ filters
- **Typing indicators**: Shows when AI is processing
- **Status indicators**: Shows online status and response time
- **Session management**: Clear chat history functionality

## Setup Instructions

### 1. Install Required Packages
```bash
pip install -r requirements.txt
```

### 2. Configure OpenAI API (Optional but Recommended)
Create a `.env` file in your project root:
```env
OPENAI_API_KEY=your_openai_api_key_here
```

If you don't have an OpenAI API key:
- The system will automatically fall back to rule-based responses
- All features work without OpenAI, just with less sophisticated natural language understanding

### 3. Database Setup
Make sure your database is initialized:
```bash
python init_db.py
```

### 4. Run the Application
```bash
python run.py
```

## How to Use the Advanced Chatbot

### Access the Chat Interface
Visit: `http://localhost:80/chat` (or your server URL + /chat)

### Example Interactions

**Contextual Conversation:**
```
User: Tôi muốn mua hoa sinh nhật
Bot: Dành cho sinh nhật, mình gợi ý các mẫu hoa sau:
1. Hoa Hồng Đỏ - 250,000₫
2. Hoa Hướng Dương - 180,000₫

User: Giá dưới 200k được không?
Bot: Dựa trên sở thích sinh nhật của bạn, mình thấy bạn quan tâm đến mức giá dưới 200,000₫. Mình có thể gợi ý:
1. Hoa Hướng Dương - 180,000₫ (còn 15 sản phẩm)
```

**Vague Query Handling:**
```
User: hoa đẹp tặng ny giá rẻ
Bot: Bạn muốn tặng ny hoa gì vậy? Mình gợi ý hoa hồng đỏ thể hiện tình yêu, hoặc hoa hướng dương mang năng lượng tích cực nhé! Với mức giá rẻ, mình có thể gợi ý các mẫu dưới 300,000₫.
```

**Personalized Recommendations:**
```
User: Tôi thích màu đỏ và hoa hồng
Bot: Với sở thích màu đỏ và hoa hồng, mình gợi ý:
1. Hoa Hồng Đỏ - 250,000₫
2. Hoa Hồng Hồng - 220,000₫
3. Hoa Hồng Trắng - 280,000₫

Bạn thích mẫu nào? Mình có thể tư vấn thêm chi tiết!
```

## API Endpoints

### Chat Interface
- `POST /api/chat` - Main chat endpoint
- `POST /api/chat/clear` - Clear chat session
- `GET /api/chat/escalations` - Get pending escalations (admin only)
- `POST /api/chat/escalations/<id>/resolve` - Mark escalation as resolved (admin only)

### Response Format
```json
{
  "message": "Bot response text",
  "user_message": "Original user message",
  "escalated": true/false,
  "escalation_reason": "Reason for escalation",
  "escalation_id": 123
}
```

## Customization Options

### Modify Recommendation Rules
Edit `app/chatbot/recommendations.py`:
- Adjust occasion-based recommendations
- Modify budget ranges
- Update color preferences

### Customize Vietnamese NLP
Edit `app/chatbot/nlp_vietnamese.py`:
- Add spelling corrections
- Modify intent patterns
- Update vague query responses

### Adjust Escalation Triggers
Edit `app/chatbot/staff_escalation.py`:
- Modify escalation triggers
- Update staff response templates
- Change notification settings

## Performance Notes

- **Response Time**: 1-3 seconds with OpenAI, instant with rule-based fallback
- **Memory Usage**: Sessions stored in Flask session (server memory)
- **Scalability**: Can handle hundreds of concurrent users
- **Database Queries**: Optimized with proper indexing

## Troubleshooting

### Common Issues:

1. **Import Errors**: Make sure all required packages are installed
2. **Database Connection**: Verify database is running and accessible
3. **OpenAI API**: Check API key validity and quota
4. **Session Issues**: Clear browser cookies if experiencing session problems

### Debug Mode:
The application runs in debug mode by default. Check the console for detailed error messages.

## Future Enhancements

Potential improvements:
- Integration with WhatsApp/Facebook Messenger
- Voice-to-text capabilities
- Image recognition for flower identification
- Advanced analytics and reporting
- Multi-language support
- Integration with payment systems