import os
import streamlit as st
import pickle
import time

from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

load_dotenv()

# ----------------------------
# Streamlit UI
# ----------------------------

st.title("WebMind AI with Gemini")
st.sidebar.title("web URLs")

urls = []

for i in range(1):
    url = st.sidebar.text_input(f"URL {i+1}")
    urls.append(url)

process_url_clicked = st.sidebar.button("Process URLs")

file_path = "faiss_store.pkl"

main_placeholder = st.empty()

# ----------------------------
# LLM
# ----------------------------

llm = ChatGoogleGenerativeAI(
    model="gemini-3-flash-preview",
    google_api_key=os.getenv("GOOGLE_API_KEY")
)

# ----------------------------
# Process URLs
# ----------------------------

if process_url_clicked:

    valid_urls = [url for url in urls if url.strip() != ""]

    # Load Data
    loader = WebBaseLoader(valid_urls)

    main_placeholder.text("Loading data...")

    data = loader.load()

    # Split Data
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )

    docs = text_splitter.split_documents(data)

    main_placeholder.text("Text splitting completed...")

    # Embeddings
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    # Create Vector Store
    vectorstore = FAISS.from_documents(
        docs,
        embeddings
    )

    main_placeholder.text("Building FAISS index...")

    time.sleep(2)

    # Save Vector Store
    with open(file_path, "wb") as f:
        pickle.dump(vectorstore, f)

    main_placeholder.text("Processing completed...")

# ----------------------------
# Question Answering
# ----------------------------

query = st.text_input("Question:")

if query:

    if os.path.exists(file_path):

        with open(file_path, "rb") as f:
            vectorstore = pickle.load(f)

        retriever = vectorstore.as_retriever()

        docs = retriever.invoke(query)

        context = "\n\n".join(
            [doc.page_content for doc in docs]
        )

        prompt = f"""
        Answer the question based on the context below.

        Context:
        {context}

        Question:
        {query}

        Answer:
        """

        response = llm.invoke(prompt)

        st.header("Answer")
        answer = response.content

        if isinstance(answer, list):

            final_answer = ""

            for item in answer:

                if isinstance(item, dict):
                    final_answer += item.get("text", "")

                else:
                    final_answer += str(item)

            st.markdown(final_answer)

        else:
            st.markdown(answer)


        # Sources
        st.subheader("Sources")

        unique_sources = set()

        for doc in docs:
            source = doc.metadata.get("source")

            if source and source not in unique_sources:
                unique_sources.add(source)
                st.write(source)