import asyncio
import traceback
from app.services.ai_service import ai_service
import google.generativeai as genai
from app.core.config import settings

async def main():
    try:
        genai.configure(api_key=settings.GEMINI_API_KEY, transport="rest")
        model = genai.GenerativeModel('gemini-1.5-flash-latest')
        response = model.generate_content("Hello")
        print("SUCCESS:", response.text)
    except Exception as e:
        print("ERROR OCCURRED")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
