import os 
from getpass import getpass
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore
import time

from langchain_groq import ChatGroq
from langchain_tavily import TavilySearch

from typing import List,Dict,Literal,Optional
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langchain_core.documents import Document

from langchain_core.messages import HumanMessage

from langgraph import StateGraph, START, END

#configure api keys 
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception as e:
    print("Exception occur while loading .env file:", e)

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


#Creating Pinecone Vector Database and Retriever

# from pinecone import Pinecone, ServerlessSpec
# from langchain_pinecone import PineconeVectorStore
# import time

INDEX_NAME = "industry-agentic-rag-kb"
NAMESPACE = "langgraph-agentic-rag"

# Connect to Pinecone
pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

# Create the index only if it does not already exist.
existing_indexes = [index_info["name"] for index_info in pc.list_indexes()]

if INDEX_NAME not in existing_indexes:
    pc.create_index(
        name=INDEX_NAME,
        dimension=384,       # all-MiniLM-L6-v2 embedding dimension
        metric="cosine",
        spec=ServerlessSpec(
            cloud="aws",
            region="us-east-1",
        ),
    )

    # Wait until Pinecone reports the new index as ready.
    while not pc.describe_index(INDEX_NAME).status["ready"]:
        time.sleep(1)

print("Pinecone index ready:", INDEX_NAME)

# Upload the document chunks and create the LangChain vector store.
vectorstore = PineconeVectorStore.from_documents(
    documents=chunk,
    embedding=embeddings,
    index_name=INDEX_NAME,
    namespace=NAMESPACE,
)

retriever = vectorstore.as_retriever(
    search_kwargs={
        "k": 4,
        "namespace": NAMESPACE,
    }
)

print("Pinecone vector database and retriever are ready.")

#Load exisiting index 

#from pinecone import Pinecone
#from langchain_pinecone import PineconeVectorStore

INDEX_NAME = "industry-agentic-rag-kb"
NAMESPACE = "langgraph-agentic-rag"

#connecting to pinecone 
pc=Pinecone(api_key=os.environ["PINECONE_API_KEY"])

index=pc.Index(INDEX_NAME)

vectorstore = PineconeVectorStore(
    index=index,
    embedding=embeddings,
    namespace=NAMESPACE,
)

retriever =vectorstore.as_retriever(
    search_kwargs={
        "k" : 4,
        "namespace": NAMESPACE,
    }
)
print("Pinecone DB ready for existing index.")

#testing the relevent document retrieval using retriever
query = "What happens if retrieved document are not relevant in Agentic RAG?"
kb_docs = retriever.invoke(query)

for i,doc in enumerate(kb_docs):
    print(f"\n--- KB   RESULT {i} ---\n    ")
    print("Source:", doc.metadata.get("source"))
    print(doc.page_content[:1000])


#initilize the Groq model 
#from langchain_groq import Groq
llm = ChatGroq(
    model = "openai/gpt-oss-20b",
    temperature =0.1,
)

print(llm.invoke("Explain Agentic Rag in once scentance ! ").content)

#initializing Tavily web seach 
#from langchain_tavily import tavilySearch

web_search =TavilySearch(
    max_results=5,
    topic="general",
    include_answer=True,
    include_raw_content = False,
)

print ("Tavily web search initialized and ready for use.")



# AcTUAL ARCHITECTURE IMPLEMENTATION AND PYDANTIC STRUCTURE

#Define Structure Decisions 
#from typing import List,Dict,Literal,Optional
#from typing_extensions import TypedDict
# from pydantic import BaseModel, Field
# from langchain_core.documents import Document

class RouteDecision(BaseModel):
    route: Literal["kb","direct"]=Field(
        description="use KB for questions needed Agentic RAG docs; direct for greetings/simple chat",
    )
class EvidenceGrade(BaseModel):
    grade: Literal["good","weak"]=Field(
        description="good means evidence can answer the question; weak means not enough evidence"
    )

class AgentState(TypedDict):
    question:str
    current_query:str
    kb_docs:List[Document]
    web_results:str
    kb_grade:str
    web_grade:str
    answer:str
    source_used:str
    retry_count:int
    
#Route the question 
#Kb= private DB , direct = answer without retrieving from KB

router_llm=llm.with_structured_output(
    RouteDecision,method="json_mode"
)

def route_question(state: AgentState):
    question = state["question"]
    decision = router_llm.invoke(f"""you are an router for Agentic RAG assistant

    Route to "kb" if the user ask about :
    -Agentic RAG
    -Langgraph agentic rag workflows
    -retrival grading 
    -query rewriting 
    -RAG architecture
    -retrival tools
    -web fallbacks in RAG

    Route to "direct" only for greetings, simple chat or simple conversation
    Question : {question} 
    return response as a valid json 
    Example: {{"route": "kb"}}
    """
    )

    print("[Router]",decision.route)
    return{
        "current_query": question,
        "source_used":decision.route
    }

def route_after_router(state: AgentState)->Literal["retriever_kb","direct_answer"]:
    if state["source_used"]=="kb":
        return "retriever_kb"
    return "direct_answer"

#Node 2 ( retrive from KB)

def retrive_kb(state:AgentState):
    question =state["current_query"]
    query = state["current_query"]
    doc=retriever.invoke(query)
    print(f"[Kb retriver] Query:{query}")
    print(f"kb[retrieved] {len(doc)} docs")
    return {"kb_docs":doc}
    
#node 3 (grade private Kb evidence))

kb_grader_llm =llm.with_structured_output(EvidenceGrade,method="json_mode")
def grade_kb_evidence(state:AgentState):
    question=state["question"]
    context="\n\n".join(
        f"Source: {doc.metadata.get('source')}\n{doc.page_content}"
        for doc in state["kb_docs"]
    )

    grade =kb_grader_llm.invoke(f'''you are an expert evidence grader 
    Question:{question}
    private kb evidence :{context}
    can this private kb evidence answer the question? 
    return "good" if yes, return "weak" if no.
    return your response as a valid json
    example: {{"grade": "good"}}
    ''')
    print("[Kb Grader] Evidence Grade:",grade.grade)
    return {"kb_grade":grade.grade}

def decide_after_kb_grade(state:AgentState)->Literal["generate_from_kb","search_web"]:
    if state["kb_grade"]=="good":
        return "generate_from_kb"
    return "search_web"

#node 4 
def search_web(state:AgentState):
    query=state["current_query"]
    print(f"[Tavily Search] Query:{query}")
    results=web_search.invoke({"query":query})

    if isinstance(results,dict):
        answer=result.get("answer","")
        results=result.get("results",[])
        lines=[]
        if answer:
            lines.append(f"Tavily answer: {answer}")
        for item in results:
            title=item.get("title","")
            url=item.get("url","")
            content=item.get("content","")
            lines.append(f"Title: {title}\nURL: {url}\nContent: {content}")
        web_text="\n\n".join(lines) if lines else str(results)

    else:
        web_text=str(results)
    print(f"[Tavily Search] Results:\n{web_text[:1000]}")
    return {
        "web_results":web_text,
        "source_used":"web"
    }

#node 5- Grade web evidence
web_grader_llm = llm.with_structured_output(EvidenceGrade,method="json_mode")
def grade_web_evidence(state:AgentState):
    question =state["question"]
    web_results=state["web_results"]
    grade = web_grader_llm.invoke(f'''you are an expert evidence grader
    Question: {question}
    web evidence: {web_results}
    can this web evidence answer the question?
    return "good" if yes, return "weak" if no.
    return your response as a valid json
    example: {{"grade": "good"}}
    ''')
    print("[Web Grader] Evidence Grade:",grade.grade)
    return {"web_grade":grade.grade}
    
MAX_RETRIES = 1
def decide_after_web_grade(state:AgentState)->Literal["generate_from_web","rewrite_query","answer_insufficient"]:
    if state["web_grade"]=="good":
        return "generate_from_web"
    if state["retry_count"]<MAX_RETRIES:
        return "rewrite_query"
    return "answer_insufficient"

#Node 6 - rewrite query
#from langchain_core.messages import HumanMessage

def rewrite_query(state:AgentState):
    question = state["question"]
    retry_count=state["retry_count"] + 1

    rewritten =llm.invoke(f'''rewrite the user question to be more specific and clear for web search, do not change the meaning of the question. \n\n
    Rewrite the question for better retrieval and web search.

Rules:
- Preserve original intent.
- Make it specific and search-friendly.
- Do not answer.
- Return only the rewritten query.

original Question: {question}''').content.strip()
    
    print(f"[Query Rewriter] Rewritten Query: {rewritten}")
    return {
        "current_query": rewritten,
        "retry_count": retry_count
    }

#Node 7 -generate answer from private KB
def generate_from_kb(state:AgentState):
    question =state["question"]
    context="\n\n".join(
        f"[Kb Source: {doc.metadata.get('source')}]\n {doc.page_content}"
        for doc in state["kb_docs"]
    )
    answer =llm.invoke(f'''
    You are an expert Technical instructor answer ONLY the private KB context
    Rules:
    -Beginner friendly explanation.
    -do Not invent unsupported information.
    -Mention that the answer is based on private KB context.
    -include source type : Private KB

    Question : {question}
    Private kb context : {context}
    ''').content.strip()

    return {
        "answer": answer,
        "source_used": "private_kb",
    }

#Node 8 - generate answer from web search 
def generate_from_web(state: AgentState):
    question = state["question"]
    web_context = state["web_results"]
    answer= llm.invoke(f'''
    you are a technical instructor 
    the private kb was insufficient to answer , so web search was used 
    Answer using ONLY the web search context
    Rules : 
    -Beginner friendly explanation
    -do not invent unsupported details
    -Mention that the answer is based on Tavily web search 
    -Include source type : Web Search
    -If URLs are present in context, include the most useful URLs in the answer
    
    Question : {question}
    web search context : {web_context }
    ''').content.strip()

    return {
        "answer": answer,
        "source_used": "web_search",
    }


#Node 9 Direct Answer to general questions
def direct_answer(state:AgentState):
    question = state["question"]
    answer = llm.invoke(f'''
    Respond briefly, naturally and clearly to the user message.
    message : {question}''').content.strip()

    return {
        "answer" : answer,
        "source_used" : "direct_answer"
    }
#Node 10 - Insufficient answerr

def insufficient_answer(state:AgentState):
    answer = "I'm sorry, I couldn't find sufficient information to answer your question. Please try rephrasing your question or ask a different one."
    return {
        "answer": answer,
        "source_used": "insufficient_answer"
    })
    


#Langgraph workflow
#from langgraph import StateGraph, START , END

Workflow =StateGraph(AgentState)

workflow.add_node("route_question",route_question)
workflow.add_node("retrive_kb",retrive_kb)
workflow.add_node("grade_kb_evidence",grade_kb_evidence)
workflow.add_node("search_web",search_web)
workflow.add_node("grade_web_evidence",grade_web_evidence)
workflow.add_node("rewrite_query",rewrite_query)
workflow.add_node("generate_from_kb",generate_from_kb)
workflow.add_node("generate_from_web",generate_from_web)
workflow.add_node("direct_answer",direct_answer)
workflow.add_node("insufficient_answer",insufficient_answer)

workflow.add_edge(START,"route_question")
workflow.add_conditional_edges(
    "route_question",
    route_after_router,
    {
        "retriever_kb":"retriever_kb",
        "direct_answer":"direct_answer"
    },
)

workflow.add_edge("retrive_kb","grade_kb_evidence")
workflow.add_conditional_edges(
    "grade_kb_evidence",
    decide_after_kb_grade,
    {
        "generate_from_kb":"generate_from_kb",
        "search_web":"search_web"
    }
)

workflow.add_edge("search_web","grade_web_evidence")
workflow.add_conditional_edges(
    "grade_web_evidence",
    decide_after_web_grade,
    {
        "generate_from_web":"generate_from_web",
        "rewrite_query":"rewrite_query",
        "answer_insufficient":"answer_insufficient"
    },
)


workflow.add_edge("rewrite_query","retrive_kb")
workflow.add_edge("generate_from_kb",END)
workflow.add_edge("generate_from_web",END)
workflow.add_edge("direct_answer",END)
workflow.add_edge("answer_insufficient",END)

app = workflow.compile()
print("Langgraph workflow compiled and ready for execution.")