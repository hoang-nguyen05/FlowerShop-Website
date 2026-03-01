from flask import session
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os

class StaffEscalation:
    """Handle escalation to human staff when needed"""
    
    ESCALATION_TRIGGERS = [
        'nhân viên', 'người thật', 'trực tiếp', 'hỗ trợ trực tiếp',
        'chuyển sang', 'nói chuyện với', 'gặp nhân viên',
        'khiếu nại', 'đổi trả', 'khiếu nại', 'bảo hành',
        'hóa đơn', 'thanh toán', 'giá đặc biệt', 'đặt hàng lớn'
    ]
    
    COMPLEX_QUERY_INDICATORS = [
        'có thể', 'muốn hỏi', 'muốn biết', 'giải thích',
        'chi tiết', 'so sánh', 'giữa', 'với', 'so với'
    ]
    
    @staticmethod
    def should_escalate(message, ai_confidence=1.0):
        """Determine if message should be escalated to human staff"""
        message_lower = message.lower()
        
        # Check for explicit escalation requests
        for trigger in StaffEscalation.ESCALATION_TRIGGERS:
            if trigger in message_lower:
                return True, "Yêu cầu hỗ trợ trực tiếp"
        
        # Check for complex queries
        complex_indicators = sum(1 for indicator in StaffEscalation.COMPLEX_QUERY_INDICATORS 
                               if indicator in message_lower)
        if complex_indicators >= 3:
            return True, "Câu hỏi phức tạp cần hỗ trợ chuyên sâu"
        
        # Check for customer frustration
        frustration_indicators = ['không hài lòng', 'chán', 'tệ', 'kém', 'lâu', 'chậm']
        if any(indicator in message_lower for indicator in frustration_indicators):
            return True, "Phát hiện dấu hiệu không hài lòng của khách hàng"
        
        # Check for sensitive topics
        sensitive_topics = ['khiếu nại', 'đổi trả', 'bảo hành', 'hóa đơn', 'thanh toán']
        if any(topic in message_lower for topic in sensitive_topics):
            return True, "Chủ đề nhạy cảm cần xử lý bởi nhân viên"
        
        # Low AI confidence escalation
        if ai_confidence < 0.3:
            return True, "Độ tin cậy của AI thấp"
        
        return False, ""
    
    @staticmethod
    def notify_staff(message, user_info=None, escalation_reason=""):
        """Notify staff about escalation request"""
        try:
            # Store escalation in session
            if 'escalations' not in session:
                session['escalations'] = []
            
            escalation_record = {
                'id': len(session['escalations']) + 1,
                'message': message,
                'user_info': user_info or StaffEscalation._get_user_info(),
                'reason': escalation_reason,
                'timestamp': datetime.utcnow().isoformat(),
                'status': 'pending'
            }
            
            session['escalations'].append(escalation_record)
            
            # Send notification (email, SMS, etc.)
            StaffEscalation._send_notification(escalation_record)
            
            return escalation_record
            
        except Exception as e:
            print(f"Error notifying staff: {e}")
            return None
    
    @staticmethod
    def get_escalation_response(escalation_reason):
        """Get appropriate response for escalation"""
        responses = {
            "Yêu cầu hỗ trợ trực tiếp": "Đã chuyển yêu cầu của bạn tới bộ phận hỗ trợ khách hàng. Nhân viên sẽ liên hệ với bạn trong vài phút nữa nhé!",
            "Câu hỏi phức tạp cần hỗ trợ chuyên sâu": "Câu hỏi của bạn khá phức tạp, mình sẽ chuyển cho chuyên viên tư vấn để hỗ trợ kỹ hơn. Bạn vui lòng chờ trong giây lát!",
            "Phát hiện dấu hiệu không hài lòng của khách hàng": "Rất tiếc vì sự bất tiện này. Mình đã chuyển yêu cầu tới bộ phận chăm sóc khách hàng để xử lý ngay cho bạn.",
            "Chủ đề nhạy cảm cần xử lý bởi nhân viên": "Đây là vấn đề quan trọng, mình sẽ chuyển ngay cho bộ phận chuyên trách xử lý. Nhân viên sẽ liên hệ với bạn sớm nhất có thể.",
            "Độ tin cậy của AI thấp": "Để đảm bảo thông tin chính xác nhất, mình sẽ chuyển câu hỏi này tới chuyên viên của cửa hàng. Bạn vui lòng chờ chút nhé!"
        }
        
        return responses.get(escalation_reason, 
                           "Mình sẽ chuyển yêu cầu của bạn tới nhân viên để hỗ trợ tốt hơn. Xin cảm ơn sự kiên nhẫn của bạn!")
    
    @staticmethod
    def _get_user_info():
        """Get basic user information for escalation"""
        return {
            'session_id': session.get('chat_session_id', 'unknown'),
            'ip_address': '127.0.0.1',  # Would get real IP in production
            'user_agent': 'Web Browser',
            'timestamp': datetime.utcnow().isoformat()
        }
    
    @staticmethod
    def _send_notification(escalation_record):
        """Send notification to staff"""
        # This would integrate with:
        # 1. Email system
        # 2. SMS notifications
        # 3. Admin dashboard
        # 4. Slack/Teams notifications
        # 5. Phone system
        
        # Example email notification (simplified)
        try:
            # Email configuration would come from environment variables
            smtp_server = os.environ.get('SMTP_SERVER', 'localhost')
            smtp_port = int(os.environ.get('SMTP_PORT', '587'))
            sender_email = os.environ.get('STAFF_EMAIL', 'support@shop.com')
            receiver_email = os.environ.get('STAFF_NOTIFICATION_EMAIL', 'staff@shop.com')
            
            # In production, you would implement actual email sending
            print(f"ESCALATION NOTIFICATION: {escalation_record}")
            
        except Exception as e:
            print(f"Failed to send staff notification: {e}")
    
    @staticmethod
    def get_pending_escalations():
        """Get all pending staff escalations"""
        escalations = session.get('escalations', [])
        return [e for e in escalations if e['status'] == 'pending']
    
    @staticmethod
    def mark_escalation_resolved(escalation_id):
        """Mark escalation as resolved"""
        escalations = session.get('escalations', [])
        for escalation in escalations:
            if escalation['id'] == escalation_id:
                escalation['status'] = 'resolved'
                escalation['resolved_at'] = datetime.utcnow().isoformat()
                break
        session['escalations'] = escalations

# Predefined staff responses for common scenarios
STAFF_RESPONSES = {
    "product_complaint": {
        "template": "Chào {customer_name}, cảm ơn bạn đã phản hồi. Chúng tôi rất tiếc về sự bất tiện này. Xin vui lòng cung cấp thêm thông tin về sản phẩm (mã đơn hàng, tên sản phẩm) để chúng tôi có thể hỗ trợ tốt hơn. Chúng tôi sẽ liên hệ lại trong vòng 2 giờ làm việc.",
        "response_time": "2 giờ làm việc"
    },
    "delivery_issue": {
        "template": "Chúng tôi rất xin lỗi về vấn đề giao hàng. Vui lòng cung cấp mã đơn hàng và thông tin chi tiết về vấn đề. Đội ngũ của chúng tôi sẽ kiểm tra ngay và cập nhật tiến độ cho bạn.",
        "response_time": "1 giờ làm việc"
    },
    "return_refund": {
        "template": "Chúng tôi có chính sách đổi trả trong vòng 24 giờ. Xin vui lòng cho biết lý do và gửi hình ảnh sản phẩm nếu có. Chúng tôi sẽ hướng dẫn chi tiết các bước tiếp theo.",
        "response_time": "Ngay lập tức"
    },
    "technical_support": {
        "template": "Xin lỗi vì sự bất tiện về kỹ thuật. Chúng tôi sẽ kiểm tra ngay và liên hệ lại với bạn sớm nhất. Bạn có thể cung cấp thêm thông tin như trình duyệt đang sử dụng, ảnh chụp màn hình lỗi (nếu có).",
        "response_time": "30 phút làm việc"
    }
}

class StaffSupportBot:
    """Enhanced bot with staff handover capabilities"""
    
    def __init__(self, chatbot_core):
        self.chatbot = chatbot_core
        self.escalation_handler = StaffEscalation()
        self.responses = STAFF_RESPONSES
    
    def process_message_with_escalation(self, user_message):
        """Process message with escalation capability"""
        # Let AI process normally first
        ai_response = self.chatbot.process_message(user_message)
        
        # Check if should escalate
        should_escalate, reason = self.escalation_handler.should_escalate(user_message)
        
        if should_escalate:
            # Get escalation response
            escalation_response = self.escalation_handler.get_escalation_response(reason)
            
            # Notify staff
            user_info = self.escalation_handler._get_user_info()
            escalation_record = self.escalation_handler.notify_staff(user_message, user_info, reason)
            
            # Combine responses
            return {
                'bot_response': f"{ai_response}\n\n{escalation_response}",
                'escalated': True,
                'escalation_reason': reason,
                'escalation_id': escalation_record['id'] if escalation_record else None
            }
        else:
            return {
                'bot_response': ai_response,
                'escalated': False,
                'escalation_reason': None
            }
    
    def get_appropriate_staff_response(self, category):
        """Get predefined staff response for category"""
        if category in self.responses:
            return self.responses[category]
        return {
            "template": "Xin chào, nhân viên cửa hàng sẽ liên hệ hỗ trợ bạn sớm nhất có thể. Bạn có thể cung cấp thêm thông tin chi tiết về nhu cầu của mình được không?",
            "response_time": "trong thời gian sớm nhất"
        }
    
    def close_interaction(self, survey_query=True):
        """Handle interaction closure with optional survey"""
        if survey_query:
            return "Cảm ơn bạn đã sử dụng dịch vụ! Bạn có thể đánh giá trải nghiệm của mình không? (1-5 sao)"
        else:
            return "Cảm ơn bạn đã trò chuyện cùng mình. Nếu cần thêm hỗ trợ, bạn có thể quay lại bất cứ lúc nào nhé! Chúc bạn một ngày tốt lành!"