import streamlit as st

from rag import generate_answer, process_urls


st.set_page_config(
    page_title="Real Estate Research Tool",
    page_icon="RE",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #18251f;
        --forest: #2f5140;
        --sage: #dce7df;
        --paper: #f7f8f5;
        --line: #d8ded9;
        --amber: #b87932;
    }
    [data-testid="stAppViewContainer"] {
        background: var(--paper);
        color: var(--ink);
    }
    [data-testid="stHeader"] {
        background: rgba(247, 248, 245, 0.92);
    }
    [data-testid="stSidebar"] {
        background: #edf1ec;
        border-right: 1px solid var(--line);
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        gap: 0.65rem;
    }
    .app-header {
        border-bottom: 1px solid var(--line);
        margin-bottom: 1.25rem;
        padding: 0.25rem 0 1.1rem;
    }
    .app-header h1 {
        font-family: Georgia, serif;
        font-size: 2.25rem;
        font-weight: 700;
        margin: 0 0 0.35rem;
        letter-spacing: 0;
    }
    .app-header p {
        color: #647168;
        margin: 0;
    }
    .answer-panel {
        background: white;
        border: 1px solid var(--line);
        border-left: 4px solid var(--forest);
        border-radius: 8px;
        padding: 1.25rem 1.35rem;
        margin-top: 0.8rem;
    }
    .source-link {
        color: var(--forest);
        display: block;
        margin: 0.25rem 0;
        word-break: break-word;
    }
    .status-box {
        background: var(--sage);
        border-radius: 8px;
        color: var(--forest);
        padding: 0.8rem 1rem;
    }
    div[data-testid="stTextInput"] input,
    div[data-testid="stTextArea"] textarea {
        border-radius: 6px;
    }
    div.stButton > button,
    div[data-testid="stFormSubmitButton"] > button {
        background: var(--forest);
        border: 1px solid var(--forest);
        border-radius: 6px;
        color: white;
        font-weight: 600;
        min-height: 2.75rem;
        width: 100%;
    }
    div.stButton > button:hover,
    div[data-testid="stFormSubmitButton"] > button:hover {
        background: #244236;
        border-color: #244236;
        color: white;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "processed" not in st.session_state:
    st.session_state.processed = False
if "answer" not in st.session_state:
    st.session_state.answer = ""
if "sources" not in st.session_state:
    st.session_state.sources = ""

with st.sidebar:
    st.markdown("### Sources")
    url1 = st.text_input("Article URL 1", key="url1")
    url2 = st.text_input("Article URL 2", key="url2")
    url3 = st.text_input("Article URL 3", key="url3")
    process_button = st.button("Process URLs", type="primary")

status = st.empty()

if process_button:
    urls = [url.strip() for url in (url1, url2, url3) if url.strip()]
    if not urls:
        st.session_state.processed = False
        status.error("Add at least one article URL.")
    else:
        invalid_urls = [url for url in urls if not url.startswith(("http://", "https://"))]
        if invalid_urls:
            st.session_state.processed = False
            status.error("Every URL must start with http:// or https://.")
        else:
            try:
                progress = st.empty()
                for step in process_urls(urls):
                    progress.markdown(f'<div class="status-box">{step}</div>', unsafe_allow_html=True)
                progress.empty()
                st.session_state.processed = True
                st.session_state.answer = ""
                st.session_state.sources = ""
                status.success("Articles processed. Ask a question below.")
            except Exception as error:
                st.session_state.processed = False
                status.error(f"Could not process the articles: {error}")

st.markdown(
    """
    <div class="app-header">
        <h1>Real Estate Research Tool</h1>
        <p>Search insights from the articles you add.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.form("question_form", clear_on_submit=False):
    query = st.text_area(
        "Question",
        placeholder="What was the 30-year fixed mortgage rate, and on what date?",
        height=100,
    )
    ask_button = st.form_submit_button("Ask")

if ask_button:
    if not st.session_state.processed:
        status.error("Process at least one article before asking a question.")
    elif not query.strip():
        status.error("Enter a question.")
    else:
        try:
            with st.spinner("Searching the articles and generating an answer..."):
                answer, sources = generate_answer(query.strip())
            st.session_state.answer = answer
            st.session_state.sources = sources
        except Exception as error:
            status.error(f"Could not generate an answer: {error}")

if st.session_state.answer:
    st.markdown('<div class="answer-panel">', unsafe_allow_html=True)
    st.subheader("Answer")
    st.write(st.session_state.answer)
    st.markdown("</div>", unsafe_allow_html=True)

    if st.session_state.sources:
        st.subheader("Sources")
        for source in st.session_state.sources.split("\n"):
            if source:
                st.markdown(f'<a class="source-link" href="{source}" target="_blank">{source}</a>', unsafe_allow_html=True)
