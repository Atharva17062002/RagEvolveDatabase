import asyncio
from crawl4ai import AsyncWebCrawler
from langchain_text_splitters import RecursiveCharacterTextSplitter, MarkdownHeaderTextSplitter
from vector_store import vector_store
from langchain_core.documents import Document

from datetime import datetime, timezone
from langchain_text_splitters import MarkdownHeaderTextSplitter

async def process_url(url: str, version: str = "latest"):
    """
    Crawls a URL, smartly chunks the content (preserve headers), and stores it in Supabase.
    """
    # 1. Crawl
    async with AsyncWebCrawler(verbose=True) as crawler:
        result = await crawler.arun(url=url)
    
    if not result.success:
        raise Exception(f"Failed to crawl {url}: {result.error_message}")
    
    # Use markdown if available, else cleaned text
    content = result.markdown or result.cleaned_html
    
    if not content:
        raise Exception("No content extracted from URL")

    # 2. Smart Chunking (Markdown)
    headers_to_split_on = [
        ("#", "Header 1"),
        ("##", "Header 2"),
        ("###", "Header 3"),
    ]
    
    markdown_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=headers_to_split_on)
    # This gives us chunks with metadata={"Header 1": "...", "Header 2": "..."}
    md_header_splits = markdown_splitter.split_text(content)

    # 3. Sub-Chunking (Recursive)
    # Even after semantic header splitting, some sections might be giant.
    # We pass them through the recursive splitter ensuring we don't exceed token limits.
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200
    )
    
    final_chunks = text_splitter.split_documents(md_header_splits)
    
    # 4. Enrich Metadata
    import hashlib
    
    current_time = datetime.now(timezone.utc).isoformat()
    base_title = result.metadata.get("title", "Scraped Content") if result.metadata else "Scraped Content"
    
    for i, chunk in enumerate(final_chunks):
        # Generate stable hash of content
        content_hash = hashlib.md5(chunk.page_content.encode("utf-8")).hexdigest()
        
        # Merge existing header metadata with our new system metadata
        chunk.metadata.update({
            "source_url": url,
            "title": base_title,
            "version": version,
            "crawled_at": current_time,
            "chunk_index": i,
            "content_hash": content_hash
        })

    if not final_chunks:
        return 0

    # 5. Store (Incremental Update)
    from vector_store import handle_incremental_ingestion
    
    try:
        # We delegate the diff logic to the vector store service
        count = await handle_incremental_ingestion(final_chunks, url)
        return count
    except Exception as e:
         print(f"Error adding documents: {e}")
         raise e
