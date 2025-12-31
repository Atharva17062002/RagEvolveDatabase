import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta, timezone
from db import supabase
from ingestion_service import process_url
import logging

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def check_and_process_libraries():
    """
    Checks for active library sources that need crawling.
    """
    logger.info("Checking for due crawl jobs...")
    
    try:
        # 1. Fetch active sources
        response = supabase.table("library_sources").select("*").eq("is_active", True).execute()
        sources = response.data
        
        current_time = datetime.now(timezone.utc)
        
        for source in sources:
            source_id = source['id']
            name = source['name']
            version = source.get('version', 'latest')
            url = source['documentation_url']
            freq_hours = source.get('crawl_frequency_hours', 24)
            last_crawled = source.get('last_crawled_at')
            
            should_crawl = False
            if not last_crawled:
                should_crawl = True
            else:
                last_crawled_dt = datetime.fromisoformat(last_crawled.replace('Z', '+00:00'))
                if (current_time - last_crawled_dt).total_seconds() / 3600 >= freq_hours:
                    should_crawl = True
            
            if should_crawl:
                logger.info(f"Triggering crawl for: {name} ({url})")
                try:
                    # Run Ingestion
                    chunks_added = await process_url(url, version)
                    
                    # Update last_crawled_at
                    supabase.table("library_sources").update({
                        "last_crawled_at": current_time.isoformat()
                    }).eq("id", source_id).execute()
                    
                    logger.info(f"Completed crawl for {name}. Added {chunks_added} chunks.")
                    
                except Exception as e:
                    logger.error(f"Failed to crawl {name}: {e}")
            else:
                logger.debug(f"Skipping {name}, not due yet.")
                
    except Exception as e:
        logger.error(f"Error in scheduler job: {e}")

async def main():
    scheduler = AsyncIOScheduler()
    
    # Check every 10 minutes (or 1 minute for now to verify)
    scheduler.add_job(check_and_process_libraries, 'interval', minutes=1)
    
    scheduler.start()
    logger.info("Scheduler started. Press Ctrl+C to exit.")
    
    # Run the initial check immediately
    await check_and_process_libraries()
    
    # Keep alive
    while True:
        await asyncio.sleep(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
