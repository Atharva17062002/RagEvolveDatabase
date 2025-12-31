import schedule
import time
import asyncio
import logging
from scheduler import check_and_process_libraries

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def job():
    """
    Wrapper to run async job synchronously for schedule library.
    """
    logger.info("Running scheduled job...")
    asyncio.run(check_and_process_libraries())

def main():
    logger.info("Starting Service with 'schedule' library...")
    
    # Run immediately on startup
    job()
    
    # Schedule every 1 minute
    # schedule.every(1).minutes.do(job)
    
    # while True:
    #     schedule.run_pending()
    #     time.sleep(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Service stopped by user.")
