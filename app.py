"""Streamlit user interface for IndianCulture AI."""
import streamlit as st
import config
from rag import RAGPipeline

st.set_page_config(page_title="IndianCulture AI", page_icon="🇮🇳", layout="wide")
st.title("🇮🇳 IndianCulture AI")
st.caption("A source-grounded assistant for exploring India's culture and heritage")

@st.cache_resource
def get_pipeline():
    return RAGPipeline()

pipeline = get_pipeline()
stats = pipeline.get_knowledge_base_stats()
with st.sidebar:
    st.header("Knowledge Base")
    st.metric("Documents", stats.get("total_documents", 0))
    st.metric("Text chunks", stats.get("total_chunks", 0))
    if stats.get("load_error"):
        st.error(f"FAISS index problem: {stats['load_error']}")
    category_label = st.selectbox("Category", ["All categories"] + config.CATEGORIES)
    category = None if category_label == "All categories" else category_label
    if not stats.get("index_ready"): st.warning("No FAISS index is loaded. Run the build command in the README.")
    if not config.GEMINI_API_KEY: st.warning("Gemini API key is missing. Add it to .env to generate answers.")
    elif st.button("Test Gemini connection"):
        with st.spinner(f"Checking {config.DEFAULT_GEMINI_MODEL} with Google Gemini..."):
            gemini_status = pipeline.test_gemini_connection()
        if gemini_status["success"]:
            st.success(gemini_status["message"])
        else:
            st.error(gemini_status["message"])
    st.divider()
    upload = st.file_uploader("Add a cultural PDF", type=["pdf"])
    upload_category = st.selectbox("PDF category", config.CATEGORIES, index=config.CATEGORIES.index(category or "other"))
    if upload and st.button("Index PDF", type="primary"):
        progress = st.progress(0, text="Preparing PDF indexing...")
        with st.spinner("Extracting, embedding and indexing PDF..."):
            import tempfile
            from pathlib import Path
            with tempfile.TemporaryDirectory() as folder:
                temp_file = Path(folder) / Path(upload.name).name
                temp_file.write_bytes(upload.getvalue())
                result = pipeline.index_new_document(
                    str(temp_file),
                    {"category": upload_category, "title": Path(upload.name).stem},
                    progress_callback=lambda text: progress.progress(0.5, text=text),
                )
        if result["success"]:
            progress.progress(1.0, text="PDF indexing completed.")
            st.success(result["message"]); st.cache_resource.clear(); st.rerun()
        else:
            progress.empty()
            st.error(result["message"])

if "chat_history" not in st.session_state: st.session_state.chat_history = []
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("Sources"):
                for source in message["sources"]:
                    st.markdown(f"- **{source['title']}** — `{source['filename']}`, page {source['page']}")

question = st.chat_input("Ask about Indian culture and heritage")
if question:
    st.session_state.chat_history.append({"role": "user", "content": question})
    with st.chat_message("user"): st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Searching the heritage documents..."):
            result = pipeline.generate_answer(question, st.session_state.chat_history[:-1], category)
        if result.get("error"):
            st.error(result["error"])
        else:
            st.markdown(result["answer"])
        if result.get("sources"):
            with st.expander("Sources"):
                for source in result["sources"]:
                    st.markdown(f"- **{source['title']}** — `{source['filename']}`, page {source['page']}")
    st.session_state.chat_history.append({"role": "assistant", "content": result["answer"], "sources": result.get("sources", [])})
