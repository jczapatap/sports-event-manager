#!/usr/bin/env python3
"""
Daily M3U8 Import Service
Automatically imports events from M3U8 playlist daily
"""

import schedule
import time
import logging
from datetime import datetime
import sys
import signal

from m3u8_importer import M3U8EventImporter

# Configuration
M3U8_URL = "http://192.151.145.66/RokuTV/roku.php?list=live"
API_URL = "http://localhost:5000/api"
AUTO_APPROVE = False  # Set to True to auto-approve imported events

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/opt/sports-event-manager/m3u8_import.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('DailyImporter')

class DailyImportService:
    """Service to run daily M3U8 imports"""
    
    def __init__(self):
        self.importer = M3U8EventImporter(api_url=API_URL)
        self.running = True
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
    
    def run_import(self):
        """Run the import process"""
        logger.info("=" * 60)
        logger.info("STARTING DAILY M3U8 IMPORT")
        logger.info("=" * 60)
        logger.info(f"URL: {M3U8_URL}")
        logger.info(f"Auto-approve: {AUTO_APPROVE}")
        
        try:
            results = self.importer.import_from_url(M3U8_URL, auto_approve=AUTO_APPROVE)
            
            logger.info("Import completed:")
            logger.info(f"  Parsed:     {results.get('total_parsed', 0)}")
            logger.info(f"  Imported:   {results.get('imported', 0)}")
            logger.info(f"  Duplicates: {results.get('duplicates', 0)}")
            logger.info(f"  Errors:     {results.get('errors', 0)}")
            
            if results.get('event_ids'):
                logger.info(f"  Event IDs: {results['event_ids']}")
            
            return results
            
        except Exception as e:
            logger.error(f"Import failed: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return {'success': False, 'error': str(e)}
    
    def schedule_daily(self, time_str: str = "06:00"):
        """
        Schedule daily import
        
        Args:
            time_str: Time to run import (HH:MM format)
        """
        logger.info(f"Scheduling daily import at {time_str}")
        schedule.every().day.at(time_str).do(self.run_import)
        
        # Also run immediately on start
        logger.info("Running initial import...")
        self.run_import()
        
        logger.info("Service started. Running schedule...")
        
        while self.running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
        
        logger.info("Service stopped")
    
    def run_once(self):
        """Run import once and exit"""
        return self.run_import()


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Daily M3U8 Event Importer')
    parser.add_argument('--once', action='store_true',
                       help='Run once and exit (no scheduling)')
    parser.add_argument('--time', default='06:00',
                       help='Time to run daily import (HH:MM format, default: 06:00)')
    parser.add_argument('--auto-approve', action='store_true',
                       help='Auto-approve imported events')
    
    args = parser.parse_args()
    
    # Update global AUTO_APPROVE if specified
    global AUTO_APPROVE
    if args.auto_approve:
        AUTO_APPROVE = True
    
    service = DailyImportService()
    
    if args.once:
        logger.info("Running single import...")
        results = service.run_once()
        return 0 if results.get('success') else 1
    else:
        logger.info("Starting daily import service...")
        service.schedule_daily(args.time)
        return 0


if __name__ == '__main__':
    sys.exit(main())
