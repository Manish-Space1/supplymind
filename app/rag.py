import app.config  # loads .env so the API key is available
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.tools import tool

DB_DIR = "chroma_db"
emb = GoogleGenerativeAIEmbeddings(model="gemini-embedding-001")
vectorstore = Chroma(collection_name="policy", embedding_function=emb, persist_directory=DB_DIR)


def build_index():
    docs = TextLoader("data/procurement_policy.md", encoding="utf-8").load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    chunks = splitter.split_documents(docs)
    vectorstore.add_documents(chunks)
    print(f"Indexed {len(chunks)} chunks into {DB_DIR}/")


@tool
def search_policy(query: str) -> str:
    """Search the company procurement policy: approval limits, preferred suppliers,
    emergency/expedited order rules, safety stock rules, supplier performance.
    Use this for any question about rules, approvals or what is allowed."""
    docs = vectorstore.similarity_search(query, k=3)
    if not docs:
        return "No matching policy found."
    return "\n\n---\n\n".join(d.page_content for d in docs)


if __name__ == "__main__":
    build_index()