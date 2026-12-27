# @Author: Dhaval Patel Copyrights Codebasics Inc. and LearnerX Pvt Ltd.

from uuid import uuid4
import os
from dotenv import load_dotenv
from pathlib import Path
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_groq import ChatGroq
from langchain_huggingface.embeddings import HuggingFaceEmbeddings

load_dotenv(dotenv_path=Path(__file__).parent / ".env", override=True)

# Constants
CHUNK_SIZE = 300  # or even 300
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
VECTORSTORE_DIR = Path(__file__).parent / "resources/vectorstore"
COLLECTION_NAME = "real_estate"

llm = None
vector_store = None


def initialize_components():
    global llm, vector_store

    if llm is None:
        model = os.getenv("GROQ_MODEL", "").strip()
        if not model or model == "MODEL_NAME_HERE":
            model = "qwen/qwen3.8-27b"
        llm = ChatGroq(model=model, temperature=0.7, max_tokens=300)

    # if vector_store is None:
    #     ef = HuggingFaceEmbeddings(
    #         model_name=EMBEDDING_MODEL,
    #         model_kwargs={"trust_remote_code": True}
    #     )

    #     # vector_store = Chroma(
    #     #     collection_name=COLLECTION_NAME,
    #     #     embedding_function=ef,
    #     #     #persist_directory=str(VECTORSTORE_DIR)
    #     # )
    #     from langchain.docstore.in_memory import InMemoryDocstore
    #     vector_store = FAISS.from_documents([], ef)



def process_urls(urls):
    """
    This function scraps data from a url and stores it in a vector db
    :param urls: input urls
    :return:
    """
    yield "Initializing Components"
    initialize_components()

    yield "Loading data...✅"
    loader = WebBaseLoader(urls)
    data = loader.load()

    data = [doc for doc in data if doc.page_content and doc.page_content.strip()]
    if not data:
        raise RuntimeError("No readable text could be loaded from the provided URLs")

    yield "Splitting text into chunks...✅"
    text_splitter = RecursiveCharacterTextSplitter(
    separators=["\n\n", "\n", ".", " "],
    chunk_size=CHUNK_SIZE,
    chunk_overlap=50  # You can also try 100 if needed
    )

    docs = text_splitter.split_documents(data)
    docs = [doc for doc in docs if doc.page_content and doc.page_content.strip()]
    if not docs:
        raise RuntimeError("No text chunks could be created from the provided URLs")

    yield "Creating vector store from documents...✅"
    global vector_store
    ef = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"trust_remote_code": True}
    )
    vector_store = FAISS.from_documents(docs, ef)

    yield "Add chunks to vector database...✅"
    uuids = [str(uuid4()) for _ in range(len(docs))]
    vector_store.add_documents(docs, ids=uuids)

    yield "Done adding docs to vector database...✅"


def generate_answer(query):
    if not vector_store:
        raise RuntimeError("Vector database is not initialized ")

    retriever = vector_store.as_retriever(search_kwargs={"k": 4})
    docs = retriever.invoke(query)
    print("\n--- Retrieved Documents ---")
    for i, doc in enumerate(docs, 1):
        print(f"\nDoc {i}:\n{doc.page_content[:1000]}")  # truncate for readability

    context = "\n\n".join(doc.page_content for doc in docs)
    prompt = (
        "Answer the question using only the provided article context. "
        "If the context does not contain the answer, say so.\n\n"
        f"Context:\n{context}\n\nQuestion: {query}"
    )
    response = llm.invoke(prompt)
    answer = response.content if hasattr(response, "content") else str(response)

    sources = []
    for doc in docs:
        source = doc.metadata.get("source")
        if source and source not in sources:
            sources.append(source)

    return str(answer).strip(), "\n".join(sources)


if __name__ == "__main__":
    urls = [
        "https://www.cnbc.com/2024/12/21/how-the-federal-reserves-rate-policy-affects-mortgages.html",
        "https://www.cnbc.com/2024/12/20/why-mortgage-rates-jumped-despite-fed-interest-rate-cut.html"
    ]

    # Run the generator to completion and print status messages
    for status in process_urls(urls):
        print(status)

    answer, sources = generate_answer("Tell me what was the 30 year fixed mortagate rate along with the date?")
    print(f"Answer: {answer}")
    print(f"Sources: {sources}")