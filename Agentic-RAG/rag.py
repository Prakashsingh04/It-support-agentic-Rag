import os 
from getpass import getpass
#configure api keys 
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception as e:
    print("Exception occur while loading .env file:", e)\

if not os.getenv("GROCQ_API_KEY"):
    os.environ["GROCQ_API_KEY"] = getpass("enter your GROCQ_API_KEY: ")
if not os.gteenv("TAVILY_API_KEY"):
    os.environ["TAVILY_API_KEY"]=getpass("enter your TAVILY_API_KEY: ")
if not os.getenv("PINECONE_API_KEY"):
    os.environ("PINECONE_API_KEY")=getpass("enter your PINECONE_API_KEY: ")

print("GROQ_API_KEY configured: ",bool(os.getenv("GROQ_API_KEY")))
print("TAVILY_API_KEY configured: ",bool(os.getenv("TAVILY_API_KEY")))
print("PINECONE_API_KEY configured: ",bool(os.gteenv("PINECONE_API_KEY")))

