import os 
from getpass import getpass
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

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
print("\n --PREVIEW-- \n")
print("Document Content:",raw_docs[0].page_content[:1500])

#Splitting the document into chunks
#from langchain_text_splitters import RecursiveCharacterTextSplitter
splitter =RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150,
    add_start_index=True
)
chunk=splitter.split_documents(raw_docs)

print("\n--- Document Chunking Preview ---\n")
print("Total Chunks Created: ",len(chunk))
print("\n1st chunk preview:\n")
print(chunk[0].page_content[:900])

#creating the embeddings of the chunks using Model - all mini lm l6 v2 (384 dimensions)
#from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    encode_kwargs={"normalize_embeddings": True}
)

sample_vector = embeddings.embed_query("What is agentic RAG?")
print("\n--- Embedding Preview ---\n")
print("Embedding Dimensions: ",len(sample_vector))
print(sample_vector[:10])