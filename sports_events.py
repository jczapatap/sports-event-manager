#!/usr/bin/env python3
"""
Sports Event Automation System
Automatically manage sports event streams
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import re

from xui_client import XUIClient, StreamMonitor

class EventStatus(Enum):
    """Event status types"""
    PENDING = "pending"
    APPROVED = "approved"
    LIVE = "live"
    FINISHED = "finished"
    DENIED = "denied"
    ERROR = "error"

class SportType(Enum):
    """Supported sport types"""
    FOOTBALL = "football"
    BASKETBALL = "basketball"
    BASEBALL = "baseball"
    TENNIS = "tennis"
    BOXING = "boxing"
    MMA = "mma"
    HOCKEY = "hockey"
    OTHER = "other"

@dataclass
class SportsEvent:
    """Sports event data structure"""
    id: Optional[int] = None
    title: str = ""
    sport_type: str = SportType.FOOTBALL.value
    league: str = ""
    team_home: str = ""
    team_away: str = ""
    event_time: str = ""  # ISO format datetime
    stream_url: str = ""
    backup_urls: List[str] = None
    alternate_sources: List[Dict[str, str]] = None  # Multiple sources with channel info
    status: str = EventStatus.PENDING.value
    stream_id: Optional[int] = None
    category_id: Optional[int] = None
    server_id: Optional[int] = None  # Server to assign stream to
    bouquet_id: Optional[int] = None  # Bouquet to add stream to
    quality: str = "HD"
    language: str = "es"
    created_at: str = ""
    approved_by: Optional[str] = None
    notes: str = ""
    
    def __post_init__(self):
        if self.backup_urls is None:
            self.backup_urls = []
        if self.alternate_sources is None:
            self.alternate_sources = []
    
    def __post_init__(self):
        if self.backup_urls is None:
            self.backup_urls = []
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'SportsEvent':
        """Create from dictionary"""
        return cls(**data)
    
    def get_stream_name(self) -> str:
        """
        Generate properly formatted stream name for XUI
        Format: [LEAGUE] HH:MM TEAM_HOME vs TEAM_AWAY
        Example: [NBA] 18:00 HORNETS vs CLIPPERS
        """
        # Get league name (use actual league, not sport type)
        league = self.league.strip() if self.league else ""
        
        # Clean up league name - remove numbers and extra words
        league = re.sub(r'\s*\d+\s*$', '', league).strip()
        league = re.sub(r'\s*(HD|SD|4K)$', '', league, flags=re.IGNORECASE).strip()
        
        # If league is too generic or empty, use sport type mapping
        if not league or league.lower() in ['sports', 'sport', 'live', '']:
            sport_map = {
                'basketball': 'NBA',
                'football': 'NFL',
                'soccer': 'SOCCER',
                'hockey': 'NHL',
                'baseball': 'MLB',
                'mma': 'UFC',
                'boxing': 'BOX',
                'tennis': 'TENNIS'
            }
            league = sport_map.get(self.sport_type.lower(), self.sport_type.upper())
        
        # Get time in HH:MM format
        time_str = "TBA"
        try:
            event_dt = datetime.fromisoformat(self.event_time)
            time_str = event_dt.strftime("%H:%M")
        except:
            pass
        
        # Build name: [LEAGUE] HH:MM TEAM1 vs TEAM2
        return f"[{league}] {time_str} {self.team_home.upper()} vs {self.team_away.upper()}"
    
    def is_live_now(self) -> bool:
        """Check if event should be live now"""
        try:
            event_dt = datetime.fromisoformat(self.event_time)
            now = datetime.now()
            # Event is live from 15 minutes before until 3 hours after
            return (event_dt - timedelta(minutes=15)) <= now <= (event_dt + timedelta(hours=3))
        except:
            return False
    
    def time_until_event(self) -> timedelta:
        """Get time until event starts"""
        try:
            event_dt = datetime.fromisoformat(self.event_time)
            return event_dt - datetime.now()
        except:
            return timedelta(days=999)


class SportsEventManager:
    """Manage sports events and automation"""
    
    def __init__(self, xui_client: XUIClient, storage_file: str = "events.json"):
        """
        Initialize event manager
        
        Args:
            xui_client: XUI API client
            storage_file: JSON file to store events
        """
        self.client = xui_client
        self.monitor = StreamMonitor(xui_client)
        self.storage_file = storage_file
        self.events: Dict[int, SportsEvent] = {}
        # Use Unix timestamp like XUI does (seconds since epoch)
        import time
        self.next_event_id = int(time.time())
        
        self.logger = logging.getLogger('SportsEventManager')
        
        # Load existing events
        self.load_events()
        
        # Get or create sports categories
        self.sports_categories = self._setup_categories()
    
    def _setup_categories(self) -> Dict[str, int]:
        """Setup sport categories in XUI panel"""
        categories = self.client.get_categories(category_type='live')
        
        category_map = {}
        
        # Check existing categories
        for cat in categories:
            cat_name = cat.get('category_name', '').lower()
            for sport in SportType:
                if sport.value in cat_name or sport.name.lower() in cat_name:
                    category_map[sport.value] = int(cat.get('category_id', 0))
        
        # Create missing categories
        for sport in SportType:
            if sport.value not in category_map:
                self.logger.info(f"Creating category for {sport.value}")
                cat = self.client.create_category(
                    name=f"Deportes - {sport.name.title()}",
                    category_type='live'
                )
                if cat:
                    category_map[sport.value] = int(cat.get('category_id', 1))
                else:
                    category_map[sport.value] = 1  # Default category
        
        self.logger.info(f"Categories setup: {category_map}")
        return category_map
    
    def load_events(self):
        """Load events from storage"""
        import time
        try:
            with open(self.storage_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.events = {
                    int(k): SportsEvent.from_dict(v) 
                    for k, v in data.get('events', {}).items()
                }
                # Always use current Unix timestamp
                saved_next_id = data.get('next_id', int(time.time()))
                current_timestamp = int(time.time())
                # Use the larger of saved or current timestamp
                self.next_event_id = max(saved_next_id, current_timestamp)
            self.logger.info(f"Loaded {len(self.events)} events from storage")
        except FileNotFoundError:
            self.logger.info("No existing events file, starting fresh")
            self.next_event_id = int(time.time())
        except Exception as e:
            self.logger.error(f"Error loading events: {str(e)}")
            self.next_event_id = int(time.time())
    
    def save_events(self):
        """Save events to storage"""
        try:
            data = {
                'events': {k: v.to_dict() for k, v in self.events.items()},
                'next_id': self.next_event_id,
                'updated_at': datetime.now().isoformat()
            }
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Saved {len(self.events)} events to storage")
        except Exception as e:
            self.logger.error(f"Error saving events: {str(e)}")
    
    def add_event(self, event: SportsEvent) -> int:
        """
        Add new event with XUI-style ID that is guaranteed unique
        
        Returns:
            Event ID (Unix timestamp with microseconds to avoid collisions)
        """
        # Use Unix timestamp with microseconds to ensure uniqueness
        import time
        
        # Get timestamp with microseconds
        timestamp = time.time()
        # Convert to integer with microseconds (13 digits instead of 10)
        # Example: 1768275582.123456 -> 1768275582123
        event_id = int(timestamp * 1000)
        
        # Extra safety: if ID already exists, increment
        while event_id in self.events:
            event_id += 1
        
        event.id = event_id
        event.status = EventStatus.PENDING.value
        event.created_at = datetime.now().isoformat()
        
        self.events[event.id] = event
        self.next_event_id = event_id + 1
        
        self.save_events()
        self.logger.info(f"Added event {event.id}: {event.title}")
        
        return event.id
    
    def approve_event(self, event_id: int, approved_by: str = "admin") -> bool:
        """
        Approve event and create stream
        
        Args:
            event_id: Event ID
            approved_by: Username of approver
            
        Returns:
            True if successful
        """
        event = self.events.get(event_id)
        if not event:
            self.logger.error(f"Event {event_id} not found")
            return False
        
        if event.status != EventStatus.PENDING.value:
            self.logger.warning(f"Event {event_id} already processed (status: {event.status})")
            return False
        
        # Get category for sport type
        category_id = 1309  # Force test_events category
        
        # Assign default server if not specified (Server #1 = Main Server)
        if not event.server_id:
            event.server_id = 1
            self.logger.info(f"Assigning default server ID: 1 (Main Server)")

            # Assign default bouquet if not specified
            if not event.bouquet_id:
                event.bouquet_id = 21
                self.logger.info(f"Assigning default bouquet ID: 21")
        
        # Create stream in XUI panel
        stream_name = event.get_stream_name()
        icon = self._get_sport_icon(event.sport_type)
        
        # Prepare stream creation parameters
        # xui_client will handle converting to stream_source[] array format
        stream_params = {
            'name': stream_name,
            'source': event.stream_url,  # Just pass the URL, xui_client handles array format
            'category_id': category_id,
            'icon': icon,
            'server_id': event.server_id,  # Always include server
            'notes': f"Event: {event.title} | {event.team_home} vs {event.team_away}"
        }
        
        # Add bouquet_id if specified
        if event.bouquet_id:
            stream_params['bouquet_id'] = event.bouquet_id
        
        self.logger.info(f"Creating stream: {stream_name}")
        self.logger.info(f"  Server: {event.server_id}, Source: {event.stream_url}")
        
        stream = self.client.create_stream(**stream_params)
        
        if not stream:
            self.logger.error(f"Failed to create stream for event {event_id}")
            event.status = EventStatus.ERROR.value
            event.notes = "Failed to create stream"
            self.save_events()
            return False
        
        # Update event
        event.stream_id = int(stream.get('id', 0))
        event.category_id = category_id
        event.status = EventStatus.APPROVED.value
        event.approved_by = approved_by
        
        self.save_events()
        self.logger.info(f"Approved event {event_id}, created stream {event.stream_id}")
        
        return True
    
    def deny_event(self, event_id: int, reason: str = "") -> bool:
        """Deny event"""
        event = self.events.get(event_id)
        if not event:
            return False
        
        event.status = EventStatus.DENIED.value
        event.notes = reason
        
        self.save_events()
        self.logger.info(f"Denied event {event_id}: {reason}")
        
        return True
    
    def start_event_stream(self, event_id: int) -> bool:
        """Start stream for event"""
        event = self.events.get(event_id)
        if not event or not event.stream_id:
            return False
        
        success = self.client.start_stream(event.stream_id)
        
        if success:
            event.status = EventStatus.LIVE.value
            self.save_events()
            self.logger.info(f"Started stream for event {event_id}")
        
        return success
    
    def stop_event_stream(self, event_id: int) -> bool:
        """Stop stream for event"""
        event = self.events.get(event_id)
        if not event or not event.stream_id:
            return False
        
        success = self.client.stop_stream(event.stream_id)
        
        if success:
            event.status = EventStatus.FINISHED.value
            self.save_events()
            self.logger.info(f"Stopped stream for event {event_id}")
        
        return success
    
    def cleanup_old_events(self, days_old: int = 7) -> int:
        """
        Clean up old finished events
        
        Args:
            days_old: Delete events older than this many days
            
        Returns:
            Number of events deleted
        """
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        to_delete = []
        
        for event_id, event in self.events.items():
            # Only delete finished, denied, or error events
            if event.status not in [EventStatus.FINISHED.value, EventStatus.DENIED.value, EventStatus.ERROR.value]:
                continue
            
            try:
                event_time = datetime.fromisoformat(event.event_time)
                if event_time < cutoff_date:
                    to_delete.append(event_id)
            except:
                continue
        
        for event_id in to_delete:
            del self.events[event_id]
        
        if to_delete:
            self.save_events()
            self.logger.info(f"Cleaned up {len(to_delete)} old events")
        
        return len(to_delete)
    
    def get_pending_events(self) -> List[SportsEvent]:
        """Get all pending events"""
        return [e for e in self.events.values() if e.status == EventStatus.PENDING.value]
    
    def get_live_events(self) -> List[SportsEvent]:
        """Get all live events"""
        return [e for e in self.events.values() if e.status == EventStatus.LIVE.value]
    
    def get_upcoming_events(self, hours: int = 24) -> List[SportsEvent]:
        """Get events starting within X hours"""
        cutoff = datetime.now() + timedelta(hours=hours)
        upcoming = []
        
        for event in self.events.values():
            if event.status in [EventStatus.APPROVED.value, EventStatus.PENDING.value]:
                try:
                    event_time = datetime.fromisoformat(event.event_time)
                    if event_time <= cutoff:
                        upcoming.append(event)
                except:
                    pass
        
        # Sort by event time
        upcoming.sort(key=lambda e: e.event_time)
        return upcoming
    
    def auto_manage_events(self):
        """
        Automatically manage event streams based on time
        - Start streams 15 minutes before event
        - Stop streams 3 hours after event start
        """
        now = datetime.now()
        
        for event in self.events.values():
            if event.status == EventStatus.APPROVED.value and event.stream_id:
                # Check if should start
                try:
                    event_time = datetime.fromisoformat(event.event_time)
                    time_diff = (event_time - now).total_seconds() / 60  # minutes
                    
                    # Start 15 minutes before
                    if -15 <= time_diff <= 0:
                        self.logger.info(f"Auto-starting event {event.id}")
                        self.start_event_stream(event.id)
                        
                except Exception as e:
                    self.logger.error(f"Error in auto-start for event {event.id}: {str(e)}")
            
            elif event.status == EventStatus.LIVE.value and event.stream_id:
                # Check if should stop
                try:
                    event_time = datetime.fromisoformat(event.event_time)
                    hours_since_start = (now - event_time).total_seconds() / 3600
                    
                    # Stop 3 hours after start
                    if hours_since_start >= 3:
                        self.logger.info(f"Auto-stopping event {event.id}")
                        self.stop_event_stream(event.id)
                        
                except Exception as e:
                    self.logger.error(f"Error in auto-stop for event {event.id}: {str(e)}")
    
    def retry_failed_event(self, event_id: int, new_url: Optional[str] = None) -> bool:
        """
        Retry a failed event with optional new URL
        
        Args:
            event_id: Event ID
            new_url: New stream URL (optional)
            
        Returns:
            True if successful
        """
        event = self.events.get(event_id)
        if not event:
            return False
        
        # Update URL if provided
        if new_url:
            # Store old URL as backup
            if event.stream_url not in event.backup_urls:
                event.backup_urls.append(event.stream_url)
            event.stream_url = new_url
        
        # Try with backup URLs if available
        elif event.backup_urls:
            # Store current URL as backup
            event.backup_urls.append(event.stream_url)
            # Use next backup URL
            event.stream_url = event.backup_urls.pop(0)
        
        # Reset status
        event.status = EventStatus.PENDING.value
        event.stream_id = None
        event.notes = "Retrying with updated URL"
        
        self.save_events()
        self.logger.info(f"Reset event {event_id} for retry")
        
        return True
    
    def monitor_live_events(self) -> List[Dict]:
        """Monitor health of all live events"""
        live_events = self.get_live_events()
        health_reports = []
        
        for event in live_events:
            if event.stream_id:
                health = self.monitor.check_stream_health(event.stream_id)
                health['event_id'] = event.id
                health['event_title'] = event.title
                health_reports.append(health)
        
        return health_reports
    
    def _get_sport_icon(self, sport_type: str) -> str:
        """Get icon URL for sport type"""
        # You can customize these URLs
        icons = {
            SportType.FOOTBALL.value: "https://example.com/icons/football.png",
            SportType.BASKETBALL.value: "https://example.com/icons/basketball.png",
            SportType.BASEBALL.value: "https://example.com/icons/baseball.png",
            SportType.TENNIS.value: "https://example.com/icons/tennis.png",
            SportType.BOXING.value: "https://example.com/icons/boxing.png",
            SportType.MMA.value: "https://example.com/icons/mma.png",
            SportType.HOCKEY.value: "https://example.com/icons/hockey.png",
        }
        return icons.get(sport_type, "")
