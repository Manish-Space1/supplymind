from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

load_dotenv()
llm = init_chat_model("google_genai:gemini-3.5-flash-lite")
