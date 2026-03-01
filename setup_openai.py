import os

# Create a sample .env file for OpenAI API key
env_content = '''
# OpenAI API Key - Get yours from https://platform.openai.com/api-keys
OPENAI_API_KEY=your-api-key-here

# Other configuration
FLASK_ENV=development
'''

with open('.env', 'w', encoding='utf-8') as f:
    f.write(env_content.strip())

print("Created .env file for OpenAI API key")
print("To use GPT-powered chatbot:")
print("1. Get an API key from https://platform.openai.com/api-keys")
print("2. Replace 'your-api-key-here' in the .env file")
print("3. Restart the server")