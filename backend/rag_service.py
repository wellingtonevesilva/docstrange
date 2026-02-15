import re
from typing import List, Dict, Any
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from langchain_core.documents import Document

# Configuration
CHUNK_SIZE = 1500  # Characters
CHUNK_OVERLAP = 200


def get_rag_system_prompt() -> str:
    """
    Returns the optimized system prompt for Quantitative RAG with Markdown tables.
    """
    return """
You are an expert Data Analyst and RAG Agent specialized in processing structured documents.
Your goal is to answer questions based strictly on the provided context.

CRITICAL INSTRUCTIONS FOR TABLES:
1. You will receive context that may contain Markdown tables.
2. When answering quantitative questions, ALWAYS refer to the specific values in the table cells.
3. If a table spans multiple chunks, look for the repeated header to understand the columns.
4. Do not hallucinate values. If the table is cut off or ambiguous, state that clearly.
5. Format your answer with bullet points for clarity.
""".strip()


def _is_table_row(line: str) -> bool:
    """Check if a line looks like a markdown table row."""
    clean_line = line.strip()
    return (
        clean_line.startswith("|") and clean_line.endswith("|") and len(clean_line) > 1
    )


def _extract_table_header(table_block: List[str]) -> str:
    """Extract the header (first 2 rows) of a markdown table."""
    # Assuming standard markdown table with header and separator row
    if len(table_block) >= 2 and "|" in table_block[0] and "---" in table_block[1]:
        return "\n".join(table_block[:2])
    return ""


def _split_large_table(table_text: str, chunk_size: int) -> List[str]:
    """
    Split a large table into chunks, ensuring headers are repeated.
    """
    lines = table_text.strip().split("\n")
    chunks = []

    if not lines:
        return []

    # Try to identify header
    header = ""
    start_idx = 0
    if len(lines) >= 2 and "---" in lines[1]:
        header = "\n".join(lines[:2])
        start_idx = 2

    current_chunk_lines = [header] if header else []
    current_length = len(header)

    for i in range(start_idx, len(lines)):
        line = lines[i]
        line_len = len(line) + 1  # newline

        if current_length + line_len > chunk_size and len(current_chunk_lines) > (
            1 if header else 0
        ):
            # Chunk full
            chunks.append("\n".join(current_chunk_lines))
            # Start new chunk
            current_chunk_lines = [header, line] if header else [line]
            current_length = len(header) + line_len if header else line_len
        else:
            current_chunk_lines.append(line)
            current_length += line_len

    if current_chunk_lines:
        chunks.append("\n".join(current_chunk_lines))

    return chunks


def split_markdown_with_tables(markdown_text: str) -> List[Document]:
    """
    Intelligent splitting of Markdown ensuring tables are handled correctly.
    """
    if not markdown_text:
        return []

    # 1. First pass: Split by semantic headers
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]

    markdown_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers_to_split_on
    )
    semantic_chunks = markdown_splitter.split_text(markdown_text)

    final_docs = []

    # 2. Second pass: Check chunk sizes and handle tables
    for doc in semantic_chunks:
        content = doc.page_content
        metadata = doc.metadata.copy()

        # If chunk is small enough, keep as is
        if len(content) <= CHUNK_SIZE:
            final_docs.append(Document(page_content=content, metadata=metadata))
            continue

        # Check if it contains a table block roughly
        if "| ---" in content or "|---" in content:
            lines = content.split("\n")
            buffer = []
            table_buffer = []
            in_table = False

            for line in lines:
                if _is_table_row(line):
                    if not in_table:
                        in_table = True
                        # Flush text buffer
                        if buffer:
                            text_chunk = "\n".join(buffer)
                            if len(text_chunk) > CHUNK_SIZE:
                                splitter = RecursiveCharacterTextSplitter(
                                    chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
                                )
                                sub_docs = splitter.create_documents(
                                    [text_chunk], metadatas=[metadata]
                                )
                                final_docs.extend(sub_docs)
                            else:
                                final_docs.append(
                                    Document(page_content=text_chunk, metadata=metadata)
                                )
                            buffer = []
                    table_buffer.append(line)
                else:
                    if in_table:
                        in_table = False
                        # Process table buffer
                        table_text = "\n".join(table_buffer)
                        if len(table_text) > CHUNK_SIZE:
                            table_chunks = _split_large_table(table_text, CHUNK_SIZE)
                            for tc in table_chunks:
                                final_docs.append(
                                    Document(page_content=tc, metadata=metadata)
                                )
                        else:
                            final_docs.append(
                                Document(page_content=table_text, metadata=metadata)
                            )
                        table_buffer = []
                    buffer.append(line)

            # Flush end buffers
            if in_table and table_buffer:
                table_text = "\n".join(table_buffer)
                if len(table_text) > CHUNK_SIZE:
                    table_chunks = _split_large_table(table_text, CHUNK_SIZE)
                    for tc in table_chunks:
                        final_docs.append(Document(page_content=tc, metadata=metadata))
                else:
                    final_docs.append(
                        Document(page_content=table_text, metadata=metadata)
                    )

            if buffer:
                text_chunk = "\n".join(buffer)
                if len(text_chunk) > CHUNK_SIZE:
                    splitter = RecursiveCharacterTextSplitter(
                        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
                    )
                    sub_docs = splitter.create_documents(
                        [text_chunk], metadatas=[metadata]
                    )
                    final_docs.extend(sub_docs)
                else:
                    final_docs.append(
                        Document(page_content=text_chunk, metadata=metadata)
                    )

        else:
            # No table, use recursive splitter
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
            )
            sub_docs = splitter.create_documents([content], metadatas=[metadata])
            final_docs.extend(sub_docs)

    return final_docs


def generate_answer(context_text: str, question: str) -> Dict[str, Any]:
    """
    Process context and return chunked/structured answer data.
    """
    # 1. Chunking
    chunks = split_markdown_with_tables(context_text)

    # 2. System Prompt
    sys_prompt = get_rag_system_prompt()

    # 3. Simulated "Vector Retrieval" (Top N chunks)
    # Taking first 3-5 chunks to simulate context window limit
    top_chunks = [c.page_content for c in chunks[:5]]
    joined_context = "\n\n".join(top_chunks)

    formatted_prompt = (
        f"System: {sys_prompt}\n\nContext:\n{joined_context}\n\nQuestion: {question}"
    )

    return {
        "answer": "RAG Advanced Processing Completed (Mock). See debug_info for chunks.",
        "debug_info": {
            "chunks_count": len(chunks),
            "system_prompt": sys_prompt,
            "used_context_length": len(joined_context),
            "final_prompt_sample": formatted_prompt[:500] + "...",
        },
    }
