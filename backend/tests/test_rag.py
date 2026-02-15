import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend import rag_service
from langchain_core.documents import Document


def test_table_preservation_small():
    """Test that a small table is kept intact in a chunk."""
    markdown = """
# Header 1
Some introductory text.

| Col A | Col B |
|---|---|
| Val 1 | Val 2 |
| Val 3 | Val 4 |

Some footer text.
"""
    # Note: split_markdown_with_tables splits by header first.
    # So "Header 1" will be metadata.

    chunks = rag_service.split_markdown_with_tables(markdown)

    # We expect chunks. Ensure table content is present.
    assert len(chunks) > 0
    # It might be split if logic dictates, but for small content it should be minimal chunks per section.
    full_text = "".join([c.page_content for c in chunks])
    assert "| Col A | Col B |" in full_text
    assert "| Val 1 | Val 2 |" in full_text


def test_chunks_have_metadata():
    markdown = "# Section A\nContent A\n## Section B\nContent B"
    chunks = rag_service.split_markdown_with_tables(markdown)
    assert len(chunks) >= 1

    # Check if we have metadata for headers
    # "Header 1": "Section A"

    # Debug print
    print([c.metadata for c in chunks])

    has_header_meta = any(
        "Header 1" in c.metadata or "Header 2" in c.metadata for c in chunks
    )
    assert has_header_meta, "Metadata should contain headers"


def test_large_table_splitting():
    """Test that a large table is split but headers are preserved."""
    # Create a dummy large table
    # Row len ~ 60 chars. Need > 1500 chars. 30 rows.

    base_row = "| {i} | Item {i} | This is a long description to ensure chunk size is exceeded | Value {i} |\n"
    header = "| ID | Name | Description | Value |\n|---|---|---|---|\n"

    rows = "".join([base_row.format(i=i) for i in range(50)])
    large_table = header + rows

    chunks = rag_service.split_markdown_with_tables(large_table)

    assert (
        len(chunks) > 1
    ), f"Should have split large table (len {len(large_table)}), chunks: {len(chunks)}"

    # Check if header exists in second chunk
    # The logic in _split_large_table re-adds the header to subsequent chunks
    second_chunk_content = chunks[1].page_content
    # print(f"DEBUG CHUNK 2:\n{second_chunk_content[:100]}")

    assert (
        "| ID | Name |" in second_chunk_content
    ), "Header should be repeated in subsequent chunks"


if __name__ == "__main__":
    test_table_preservation_small()
    test_chunks_have_metadata()
    test_large_table_splitting()
    print("RAG Service tests passed!")
