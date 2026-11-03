import os 
from getpass import getpass
from langchain_community.document_loaders import WebBaseLoader

#configure api keys 
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception as e:
    print("Exception occur while loading .env file:", e)\

if not os.getenv("GROQ_API_KEY"):
    os.environ["GROQ_API_KEY"] = getpass("enter your GROQ_API_KEY: ")
if not os.getenv("TAVILY_API_KEY"):
    os.environ["TAVILY_API_KEY"]=getpass("enter your TAVILY_API_KEY: ")
if not os.getenv("PINECONE_API_KEY"):
    os.environ["PINECONE_API_KEY"]=getpass("enter your PINECONE_API_KEY: ")

print("GROQ_API_KEY configured: ",bool(os.getenv("GROQ_API_KEY")))
print("TAVILY_API_KEY configured: ",bool(os.getenv("TAVILY_API_KEY")))
print("PINECONE_API_KEY configured: ",bool(os.getenv("PINECONE_API_KEY")))

# loading documnet

Source_URL ="https://docs.langchain.com/oss/python/langgraph/agentic-rag"
#useragent skipped for demo pusrpose will set during deployment time
loader = WebBaseLoader(web_path=Source_URL)

raw_docs = loader.load()
#printing content of the document
print("\n--- Document Verification ---")
print("Document loaded of length: ",len(raw_docs))
print("Document Source :", raw_docs[0].metadata.get("source"))
print("Document Content:",raw_docs[0].page_content[:1500])

