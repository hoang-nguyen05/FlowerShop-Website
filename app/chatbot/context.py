from flask import session
from datetime import datetime, timedelta
import json
import uuid

class ConversationContext:
    """Manages conversation context and session state"""
    
    def __init__(self, session_key='chat_context'):
        self.session_key = session_key
        self.max_history = 10  # Keep last 10 messages
        self.max_session_duration = timedelta(hours=24)  # Session expires after 24 hours
        
    def get_session_id(self):
        """Get or create session ID"""
        if 'chat_session_id' not in session:
            session['chat_session_id'] = str(uuid.uuid4())
            session['chat_started_at'] = datetime.utcnow().isoformat()
        return session['chat_session_id']
    
    def get_context(self):
        """Retrieve conversation context from session"""
        session_id = self.get_session_id()
        
        # Check if session expired
        if 'chat_started_at' in session:
            started_at = datetime.fromisoformat(session['chat_started_at'])
            if datetime.utcnow() - started_at > self.max_session_duration:
                self.clear_context()
                return self._create_empty_context()
        
        if self.session_key not in session:
            session[self.session_key] = self._create_empty_context()
        
        return session[self.session_key]
    
    def update_context(self, user_message, bot_response, intent_data=None):
        """Update conversation context with new interaction"""
        context = self.get_context()
        
        # Add message to history
        context['history'].append({
            'user': user_message,
            'bot': bot_response,
            'timestamp': datetime.utcnow().isoformat(),
            'intent': intent_data
        })
        
        # Keep only recent history
        if len(context['history']) > self.max_history:
            context['history'] = context['history'][-self.max_history:]
        
        # Update user preferences
        if intent_data:
            self._update_preferences(context, intent_data)
        
        session[self.session_key] = context
        return context
    
    def _create_empty_context(self):
        """Create empty conversation context"""
        return {
            'history': [],
            'preferences': {
                'budget_range': None,
                'preferred_occasions': [],
                'favorite_colors': [],
                'preferred_categories': []
            },
            'current_intent': None,
            'session_id': self.get_session_id(),
            'created_at': datetime.utcnow().isoformat()
        }
    
    def _update_preferences(self, context, intent_data):
        """Update user preferences based on intent data"""
        prefs = context['preferences']
        
        # Update budget preference
        if intent_data.get('budget'):
            prefs['budget_range'] = intent_data['budget']
        
        # Update occasion preferences
        if intent_data.get('occasion'):
            occasion = intent_data['occasion']
            if occasion not in prefs['preferred_occasions']:
                prefs['preferred_occasions'].append(occasion)
        
        # Update color preferences
        if intent_data.get('colors'):
            for color in intent_data['colors']:
                if color not in prefs['favorite_colors']:
                    prefs['favorite_colors'].append(color)
        
        # Update category preferences
        if intent_data.get('categories'):
            for category in intent_data['categories']:
                if category not in prefs['preferred_categories']:
                    prefs['preferred_categories'].append(category)
    
    def get_user_preferences(self):
        """Get current user preferences"""
        context = self.get_context()
        return context['preferences']
    
    def get_conversation_history(self):
        """Get recent conversation history"""
        context = self.get_context()
        return context['history']
    
    def clear_context(self):
        """Clear conversation context"""
        if self.session_key in session:
            del session[self.session_key]
        if 'chat_session_id' in session:
            del session['chat_session_id']
        if 'chat_started_at' in session:
            del session['chat_started_at']
    
    def get_context_summary(self):
        """Get a summary of conversation context for AI"""
        context = self.get_context()
        history = context['history']
        preferences = context['preferences']
        
        summary = "Cuộc trò chuyện trước:\n"
        for msg in history[-3:]:  # Last 3 interactions
            summary += f"Khách: {msg['user']}\nTrợ lý: {msg['bot']}\n\n"
        
        # Add preferences summary
        if preferences['budget_range']:
            summary += f"Ngân sách: {preferences['budget_range']}\n"
        if preferences['preferred_occasions']:
            summary += f"Dịp tặng: {', '.join(preferences['preferred_occasions'])}\n"
        if preferences['favorite_colors']:
            summary += f"Màu sắc yêu thích: {', '.join(preferences['favorite_colors'])}\n"
        if preferences['preferred_categories']:
            summary += f"Loại hoa ưa thích: {', '.join(preferences['preferred_categories'])}\n"
        
        return summary