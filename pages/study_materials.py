"""
Study Materials page: PDF upload, processing, and management.
"""
import streamlit as st
import os
from backend.database import get_session
from backend.models import Subject, Document
from rag.retriever import process_document, save_uploaded_file
from utils.helpers import require_auth


def show_study_materials():
    user = require_auth()
    db = get_session()
    try:
        st.markdown('<div class="main-header"><h1>📄 Study Materials</h1>'
                    '<p>Upload your notes, textbooks, and PDFs to enhance AI-powered learning</p></div>',
                    unsafe_allow_html=True)

        subjects = db.query(Subject).all()

        col1, col2 = st.columns([1, 1])

        with col1:
            st.subheader("📤 Upload Document")

            uploaded_file = st.file_uploader(
                "Upload PDF",
                type=["pdf"],
                help="Upload your study notes, textbook chapters, or course material (max 50MB)"
            )

            if subjects:
                subject_names = ["(No specific subject)"] + [s.name for s in subjects]
                selected_subject_name = st.selectbox("Associated Subject", subject_names)
                selected_subject = next(
                    (s for s in subjects if s.name == selected_subject_name), None
                )
            else:
                selected_subject = None

            if uploaded_file:
                file_size_mb = len(uploaded_file.getbuffer()) / (1024 * 1024)
                st.info(f"📁 **{uploaded_file.name}** ({file_size_mb:.1f} MB)")

                if file_size_mb > 50:
                    st.error("File exceeds 50MB limit.")
                elif st.button("⚙️ Process & Add to RAG", type="primary", use_container_width=True):
                    # Check for duplicate
                    existing = db.query(Document).filter(
                        Document.student_id == user["id"],
                        Document.filename == uploaded_file.name
                    ).first()

                    if existing:
                        st.warning(f"'{uploaded_file.name}' is already uploaded. Delete it first to re-upload.")
                    else:
                        with st.spinner("Processing PDF..."):
                            # Save file
                            file_path = save_uploaded_file(uploaded_file, user["id"])

                            # Process
                            result = process_document(
                                file_path=file_path,
                                student_id=user["id"],
                                subject=selected_subject.name if selected_subject else ""
                            )

                        if result["success"]:
                            # Save to DB
                            doc = Document(
                                student_id=user["id"],
                                subject_id=selected_subject.id if selected_subject else None,
                                filename=uploaded_file.name,
                                file_path=file_path,
                                chunk_count=result["chunk_count"],
                                processed=True
                            )
                            db.add(doc)
                            db.commit()
                            st.success(f"✅ {result['message']}")
                            st.balloons()
                        else:
                            # Clean up file on failure
                            if os.path.exists(file_path):
                                os.remove(file_path)
                            st.error(f"Failed to process: {result['error']}")

        with col2:
            st.subheader("📚 Your Documents")

            docs = db.query(Document).filter(
                Document.student_id == user["id"]
            ).order_by(Document.uploaded_at.desc()).all()

            if not docs:
                st.info("No documents uploaded yet. Upload your study material to get RAG-powered AI responses!")
            else:
                for doc in docs:
                    with st.container():
                        col_info, col_actions = st.columns([3, 1])
                        with col_info:
                            status = "✅" if doc.processed else "⏳"
                            st.markdown(f"**{status} {doc.filename}**")
                            subject_label = ""
                            if doc.subject_id:
                                subj = next((s for s in subjects if s.id == doc.subject_id), None)
                                subject_label = f" | {subj.name}" if subj else ""
                            st.caption(
                                f"📦 {doc.chunk_count} chunks{subject_label} | "
                                f"📅 {doc.uploaded_at.strftime('%Y-%m-%d') if doc.uploaded_at else ''}"
                            )
                        with col_actions:
                            if st.button("🗑️ Delete", key=f"del_{doc.id}", use_container_width=True):
                                # Remove from filesystem
                                if os.path.exists(doc.file_path):
                                    os.remove(doc.file_path)
                                db.delete(doc)
                                db.commit()
                                st.success("Document deleted.")
                                st.rerun()
                        st.markdown("---")

        # How RAG works
        with st.expander("ℹ️ How RAG Works"):
            st.markdown("""
            **Retrieval-Augmented Generation (RAG)** enhances AI responses by:

            1. **PDF → Text**: Text is extracted from your uploaded PDF
            2. **Chunking**: Text is split into manageable chunks
            3. **Embeddings**: Each chunk is converted to a semantic vector
            4. **FAISS Index**: Vectors are stored for fast similarity search
            5. **Retrieval**: When you ask a question, the most relevant chunks are found
            6. **Augmentation**: Retrieved text is sent to Gemini as context
            7. **Response**: Gemini answers using your specific study material

            This means the AI can reference **your exact notes** when answering questions!
            """)

    finally:
        db.close()
