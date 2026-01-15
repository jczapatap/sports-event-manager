#!/usr/bin/env python3
"""
Sports Event Automation Daemon
Background service to automatically manage events
"""

import time
import logging
import signal
import sys
from datetime import datetime
from typing import Optional
import schedule

from xui_client import XUIClient
from sports_events import SportsEventManager

class EventAutomationDaemon:
    """Background daemon for event automation"""
    
    def __init__(self, xui_client: XUIClient, event_manager: SportsEventManager):
        """
        Initialize daemon
        
        Args:
            xui_client: XUI API client
            event_manager: Event manager instance
        """
        self.client = xui_client
        self.manager = event_manager
        self.running = False
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('automation_daemon.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger('AutomationDaemon')
        
        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        self.logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.stop()
    
    def check_and_start_events(self):
        """Check if any events should start now"""
        try:
            self.logger.info("Checking events to start...")
            self.manager.auto_manage_events()
        except Exception as e:
            self.logger.error(f"Error in check_and_start_events: {str(e)}")
    
    def monitor_live_streams(self):
        """Monitor health of live streams"""
        try:
            self.logger.info("Monitoring live streams...")
            health_reports = self.manager.monitor_live_events()
            
            for report in health_reports:
                if not report.get('healthy'):
                    self.logger.warning(
                        f"Unhealthy stream detected: Event {report.get('event_id')} "
                        f"- {report.get('event_title')}"
                    )
                    
                    # You can implement auto-recovery here
                    # For example, restart the stream or try backup URL
                    
        except Exception as e:
            self.logger.error(f"Error in monitor_live_streams: {str(e)}")
    
    def cleanup_finished_events(self):
        """Clean up old finished events"""
        try:
            self.logger.info("Cleaning up old finished events...")
            
            # Clean up events older than 7 days
            deleted_count = self.manager.cleanup_old_events(days_old=7)
            
            if deleted_count > 0:
                self.logger.info(f"✓ Cleaned up {deleted_count} old events")
            else:
                self.logger.info("No old events to clean up")
                
        except Exception as e:
            self.logger.error(f"Error in cleanup: {str(e)}")
    
    def daily_report(self):
        """Generate daily report"""
        try:
            self.logger.info("Generating daily report...")
            
            pending = len(self.manager.get_pending_events())
            live = len(self.manager.get_live_events())
            upcoming = len(self.manager.get_upcoming_events(hours=24))
            
            self.logger.info(f"Daily Report: {pending} pending, {live} live, {upcoming} upcoming")
            
        except Exception as e:
            self.logger.error(f"Error in daily_report: {str(e)}")
    
    def setup_schedule(self):
        """Setup scheduled tasks"""
        # Check events every 5 minutes
        schedule.every(5).minutes.do(self.check_and_start_events)
        
        # Monitor streams every 2 minutes
        schedule.every(2).minutes.do(self.monitor_live_streams)
        
        # Cleanup once per day at 3 AM
        schedule.every().day.at("03:00").do(self.cleanup_finished_events)
        
        # Daily report at 8 AM
        schedule.every().day.at("08:00").do(self.daily_report)
        
        self.logger.info("Schedule configured:")
        self.logger.info("  - Event management: Every 5 minutes")
        self.logger.info("  - Stream monitoring: Every 2 minutes")
        self.logger.info("  - Cleanup: Daily at 3:00 AM")
        self.logger.info("  - Report: Daily at 8:00 AM")
    
    def start(self):
        """Start the daemon"""
        self.logger.info("=" * 60)
        self.logger.info("Sports Event Automation Daemon Starting")
        self.logger.info("=" * 60)
        
        self.running = True
        self.setup_schedule()
        
        # Run initial checks
        self.logger.info("Running initial checks...")
        self.check_and_start_events()
        self.monitor_live_streams()
        
        self.logger.info("Daemon started successfully. Running schedule...")
        
        # Main loop
        try:
            while self.running:
                schedule.run_pending()
                time.sleep(1)
        except Exception as e:
            self.logger.error(f"Fatal error in main loop: {str(e)}")
            self.stop()
    
    def stop(self):
        """Stop the daemon"""
        self.logger.info("Stopping daemon...")
        self.running = False
        schedule.clear()
        self.logger.info("Daemon stopped")
        sys.exit(0)


def main():
    """Main entry point"""
    # Configuration
    BASE_URL = "https://89.117.75.43/rnVKrSLe/"
    API_KEY = "745A05F3D735ECBAA4B796A37D83376B"
    
    print("Initializing Sports Event Automation Daemon...")
    
    # Create XUI client
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    # Create event manager
    event_manager = SportsEventManager(client, storage_file="events.json")
    
    # Create and start daemon
    daemon = EventAutomationDaemon(client, event_manager)
    
    print("Starting daemon (press Ctrl+C to stop)...")
    daemon.start()


if __name__ == "__main__":
    main()
