#!/usr/bin/env python3
"""
M3U8 Event Importer
Automatically imports sports events from M3U8 playlist
"""

import re
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
import logging
from dataclasses import dataclass

@dataclass
class M3U8Event:
    """Parsed M3U8 event"""
    raw_title: str
    sport: str
    team_home: str
    team_away: str
    time_str: str
    event_time: str  # ISO format
    stream_url: str
    league: str
    channel_id: str
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for API"""
        return {
            'title': f"{self.sport} - {self.team_home} vs {self.team_away}",
            'sport_type': self._map_sport_type(),
            'league': self.league,
            'team_home': self.team_home,
            'team_away': self.team_away,
            'event_time': self.event_time,
            'stream_url': self.stream_url,
            'quality': 'HD',  # Default
            'language': 'en',
            'notes': f"Imported from M3U8: {self.raw_title}"
        }
    
    def _map_sport_type(self) -> str:
        """Map sport name to sport_type enum"""
        sport_lower = self.sport.lower()
        
        if 'nba' in sport_lower or 'basketball' in sport_lower:
            return 'basketball'
        elif 'nfl' in sport_lower or 'football' in sport_lower and 'american' in sport_lower:
            return 'football'
        elif 'mlb' in sport_lower or 'baseball' in sport_lower:
            return 'baseball'
        elif 'nhl' in sport_lower or 'hockey' in sport_lower:
            return 'hockey'
        elif 'mma' in sport_lower or 'ufc' in sport_lower:
            return 'mma'
        elif 'box' in sport_lower or 'boxing' in sport_lower:
            return 'boxing'
        elif 'tennis' in sport_lower:
            return 'tennis'
        elif 'soccer' in sport_lower or 'futbol' in sport_lower:
            return 'football'
        else:
            return 'other'


class M3U8Parser:
    """Parser for M3U8 playlists with sports events"""
    
    def __init__(self):
        self.logger = logging.getLogger('M3U8Parser')
    
    def fetch_playlist(self, url: str) -> str:
        """Fetch M3U8 playlist content"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            return response.text
        except Exception as e:
            self.logger.error(f"Error fetching playlist: {str(e)}")
            return ""
    
    def parse_playlist(self, content: str) -> List[M3U8Event]:
        """Parse M3U8 content and extract events"""
        events = []
        lines = content.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Look for #EXTINF lines
            if line.startswith('#EXTINF'):
                # Get the metadata
                extinf_line = line
                
                # Next non-empty line should be the URL
                i += 1
                url_line = ""
                while i < len(lines):
                    if lines[i].strip():
                        url_line = lines[i].strip()
                        break
                    i += 1
                
                if url_line:
                    event = self._parse_extinf(extinf_line, url_line)
                    if event:
                        events.append(event)
            
            i += 1
        
        self.logger.info(f"Parsed {len(events)} events from playlist")
        return events
    
    def _parse_extinf(self, extinf_line: str, url: str) -> Optional[M3U8Event]:
        """Parse EXTINF line and extract event information"""
        
        # Extract tvg-name (this contains the event info)
        name_match = re.search(r'tvg-name="([^"]+)"', extinf_line)
        if not name_match:
            return None
        
        raw_title = name_match.group(1)
        
        # FILTER: Only process lines that look like sports events
        # Sports events have patterns like: TEAM @ TEAM or TEAM vs TEAM
        # Regular channels typically don't have these patterns
        
        # Check for team patterns first (@ or vs between words)
        has_teams = bool(re.search(r'[A-Z][A-Za-z\s]+\s*[@vs/]\s*[A-Z][A-Za-z\s]+', raw_title, re.IGNORECASE))
        
        # Check for sports keywords
        sports_keywords = ['NBA', 'NFL', 'MLB', 'NHL', 'MMA', 'UFC', 'BOX', 'BOXING', 
                          'SOCCER', 'TENNIS', 'FUTBOL', 'BASKETBALL', 'FOOTBALL', 
                          'BASEBALL', 'HOCKEY', 'FIGHT', 'MATCH', 'GAME']
        has_sport_keyword = any(keyword in raw_title.upper() for keyword in sports_keywords)
        
        # Check for time patterns (events have times like 6:00PM)
        has_time = bool(re.search(r'\d{1,2}:\d{2}\s*(?:AM|PM|am|pm)', raw_title))
        
        # Skip if it doesn't look like a sports event
        # Must have teams AND (sport keyword OR time)
        if not has_teams:
            self.logger.debug(f"Skipping (no teams pattern): {raw_title}")
            return None
        
        if not (has_sport_keyword or has_time):
            self.logger.debug(f"Skipping (no sport/time): {raw_title}")
            return None
        
        # Additional filters to exclude common channel names
        exclude_patterns = [
            r'^[A-Z]{2,4}$',  # Just abbreviations like "ESPN", "HBO"
            r'^\d+\s*[A-Z]{2,4}$',  # Channel numbers like "007 ESPN"
            r'CHANNEL\s*\d+',
            r'^\d+\s+[A-Z]+\s*$',  # "007 HBO"
        ]
        
        for pattern in exclude_patterns:
            if re.match(pattern, raw_title.strip(), re.IGNORECASE):
                self.logger.debug(f"Skipping (matches exclude pattern): {raw_title}")
                return None
        
        # Extract sport (NBA, NFL, MLB, etc.)
        sport_match = re.search(r'(NBA|NFL|MLB|NHL|MMA|UFC|BOX|BOXING|SOCCER|TENNIS|FUTBOL)', raw_title, re.IGNORECASE)
        sport = sport_match.group(1) if sport_match else "Sports"
        
        # Extract teams (pattern: TEAM1 @ TEAM2 or TEAM1 vs TEAM2 or TEAM1 / TEAM2)
        # Improved regex to capture team names better
        teams_match = re.search(r'([A-Z][A-Za-z\s]{2,}?)\s*[@/vs]\s*([A-Z][A-Za-z\s]{2,}?)(?:\s*[-\|:]|$)', raw_title, re.IGNORECASE)
        
        if not teams_match:
            # Try alternative pattern with more flexible matching
            teams_match = re.search(r'/\s*([A-Z][A-Za-z\s]+?)\s+[@vs/]\s+([A-Z][A-Za-z\s]+?)(?:\s*[-\|:]|$)', raw_title)
        
        if not teams_match:
            self.logger.warning(f"Could not extract teams from: {raw_title}")
            return None
        
        team_home = teams_match.group(1).strip()
        team_away = teams_match.group(2).strip()
        
        # Clean team names - remove trailing numbers and extra words
        team_home = re.sub(r'\s+\d+$', '', team_home).strip()
        team_away = re.sub(r'\s+\d+$', '', team_away).strip()
        
        # Skip if team names are too short (likely not real teams)
        if len(team_home) < 2 or len(team_away) < 2:
            self.logger.debug(f"Skipping (team names too short): {raw_title}")
            return None
        
        # CRITICAL: Filter out channel names disguised as teams
        # Channels often have words like: Channel, TV, HD, Sports, Sky, Fox, One, Network
        channel_words = ['CHANNEL', 'SPORTS', 'SKY', 'FOX', 'ESPN', 'HBO', 'ONE', 
                        'NETWORK', 'TV', 'HD', 'SD', '4K', 'PLUS', 'PREMIER']
        
        team_home_upper = team_home.upper()
        team_away_upper = team_away.upper()
        
        # If team name is ONLY a channel word, skip it
        if team_home_upper in channel_words or team_away_upper in channel_words:
            self.logger.debug(f"Skipping (channel word as team): {raw_title}")
            return None
        
        # If both teams have same base name (like "ONE Soccer vs ONE Soccer"), skip
        if team_home.upper() == team_away.upper():
            self.logger.debug(f"Skipping (identical teams): {raw_title}")
            return None
        
        # If team name contains multiple channel indicators, skip
        home_channel_count = sum(1 for word in channel_words if word in team_home_upper)
        away_channel_count = sum(1 for word in channel_words if word in team_away_upper)
        
        if home_channel_count >= 2 or away_channel_count >= 2:
            self.logger.debug(f"Skipping (multiple channel words): {raw_title}")
            return None
        
        # If "team" name has "vs" in it (like parsing error), skip
        if ' vs ' in team_home.lower() or ' vs ' in team_away.lower():
            self.logger.debug(f"Skipping (vs in team name): {raw_title}")
            return None
        
        # Additional validation: Real team names usually don't have these patterns
        invalid_patterns = [
            r'^(SPORTS|SKY|FOX|ONE|HBO|ESPN|TV|CHANNEL)\s',  # Starts with channel word
            r'\s(SPORTS|SKY|FOX|HBO|ESPN|TV|CHANNEL)$',      # Ends with channel word
            r'^\d+\s+(USA|UK|MX|CA|ES)',                     # Channel number + country
        ]
        
        for pattern in invalid_patterns:
            if re.search(pattern, team_home_upper) or re.search(pattern, team_away_upper):
                self.logger.debug(f"Skipping (invalid team pattern): {raw_title}")
                return None
        
        # Extract time (pattern: 6:00PM, 6:00 PM, etc.)
        time_match = re.search(r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))', raw_title, re.IGNORECASE)
        time_str = time_match.group(1) if time_match else "TBA"
        
        # Extract league/channel info (everything after the sport but before time)
        league_match = re.search(r':\s*([^/\-]+?)(?:/|\-|$)', raw_title)
        league = league_match.group(1).strip() if league_match else sport
        
        # Clean league name
        league = re.sub(r'\d+', '', league).strip()
        if not league:
            league = sport
        
        # Extract channel ID from title (e.g., "007")
        channel_match = re.search(r'^(\d{3})', raw_title)
        channel_id = channel_match.group(1) if channel_match else ""
        
        # Convert time to ISO format
        event_time = self._parse_event_time(time_str)
        
        self.logger.info(f"✓ Parsed event: {team_home} vs {team_away} ({sport})")
        
        return M3U8Event(
            raw_title=raw_title,
            sport=sport,
            team_home=team_home,
            team_away=team_away,
            time_str=time_str,
            event_time=event_time,
            stream_url=url,
            league=league,
            channel_id=channel_id
        )
    
    def _parse_event_time(self, time_str: str) -> str:
        """
        Parse time string and convert to ISO format
        Assumes event is today or tomorrow based on current time
        """
        try:
            # Clean up time string
            time_str = time_str.strip().upper()
            
            # Parse time
            time_formats = [
                '%I:%M%p',      # 6:00PM
                '%I:%M %p',     # 6:00 PM
                '%H:%M',        # 18:00
            ]
            
            parsed_time = None
            for fmt in time_formats:
                try:
                    parsed_time = datetime.strptime(time_str, fmt).time()
                    break
                except ValueError:
                    continue
            
            if not parsed_time:
                # Default to today at 8 PM if can't parse
                return datetime.now().replace(hour=20, minute=0, second=0).isoformat()
            
            # Combine with today's date
            now = datetime.now()
            event_datetime = datetime.combine(now.date(), parsed_time)
            
            # If event time is in the past (more than 2 hours ago), assume it's tomorrow
            if (now - event_datetime).total_seconds() > 7200:
                event_datetime += timedelta(days=1)
            
            return event_datetime.isoformat()
            
        except Exception as e:
            self.logger.error(f"Error parsing time '{time_str}': {str(e)}")
            # Default to today at 8 PM
            return datetime.now().replace(hour=20, minute=0, second=0).isoformat()


class M3U8EventImporter:
    """Manages automatic import of events from M3U8"""
    
    def __init__(self, api_url: str = "http://localhost:5000/api"):
        self.api_url = api_url
        self.parser = M3U8Parser()
        self.logger = logging.getLogger('M3U8Importer')
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def import_from_url(self, playlist_url: str, auto_approve: bool = False) -> Dict:
        """
        Import events from M3U8 URL
        
        Args:
            playlist_url: URL of the M3U8 playlist
            auto_approve: If True, automatically approve imported events
            
        Returns:
            Dictionary with import results
        """
        self.logger.info(f"Starting import from: {playlist_url}")
        
        # Fetch playlist
        content = self.parser.fetch_playlist(playlist_url)
        if not content:
            return {
                'success': False,
                'error': 'Failed to fetch playlist'
            }
        
        # Parse events
        parsed_events = self.parser.parse_playlist(content)
        
        if not parsed_events:
            return {
                'success': False,
                'error': 'No events found in playlist'
            }
        
        # Get existing events to avoid duplicates
        existing_events = self._get_existing_events()
        
        # Import each event
        results = {
            'total_parsed': len(parsed_events),
            'imported': 0,
            'duplicates': 0,
            'alternate_sources_added': 0,
            'errors': 0,
            'event_ids': []
        }
        
        for event in parsed_events:
            # Check for duplicates
            is_dup, existing_event = self._is_duplicate(event, existing_events)
            
            if is_dup and existing_event:
                # Same game but different channel - add as alternate source
                self.logger.info(f"Same event found, adding alternate source: {event.team_home} vs {event.team_away} ({event.raw_title})")
                
                # Extract channel info from raw title
                channel_info = event.raw_title.split(':')[0] if ':' in event.raw_title else event.channel_id
                
                if self._add_alternate_source(existing_event['id'], event.stream_url, channel_info):
                    results['alternate_sources_added'] += 1
                    self.logger.info(f"Added alternate source from: {channel_info}")
                else:
                    # If can't add as alternate, count as duplicate
                    results['duplicates'] += 1
                    self.logger.info(f"Skipping duplicate: {event.team_home} vs {event.team_away}")
                
                continue
            
            # Create event
            event_data = event.to_dict()
            
            # Add channel info to notes
            channel_info = event.raw_title.split(':')[0] if ':' in event.raw_title else ""
            if channel_info:
                event_data['notes'] = f"Imported from M3U8: {event.raw_title}"
            
            created = self._create_event(event_data)
            
            if created:
                results['imported'] += 1
                results['event_ids'].append(created['event_id'])
                self.logger.info(f"Imported: {event.team_home} vs {event.team_away}")
                
                # Update existing_events list for duplicate detection
                existing_events.append(event_data)
                existing_events[-1]['id'] = created['event_id']
                
                # Auto-approve if requested
                if auto_approve:
                    self._approve_event(created['event_id'])
            else:
                results['errors'] += 1
        
        results['success'] = True
        self.logger.info(f"Import complete: {results['imported']} imported, {results['duplicates']} duplicates, {results['alternate_sources_added']} alternate sources, {results['errors']} errors")
        
        return results
    
    def _get_existing_events(self) -> List[Dict]:
        """Get list of existing events"""
        try:
            response = requests.get(f"{self.api_url}/events", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('events', [])
        except Exception as e:
            self.logger.error(f"Error fetching existing events: {str(e)}")
        return []
    
    def _is_duplicate(self, new_event: M3U8Event, existing_events: List[Dict]) -> bool:
        """
        Check if event already exists
        Returns tuple: (is_duplicate, existing_event_data or None)
        """
        for existing in existing_events:
            # Check if teams and date match (same game)
            if (existing.get('team_home', '').lower() == new_event.team_home.lower() and
                existing.get('team_away', '').lower() == new_event.team_away.lower()):
                
                # Check if date is within same day
                try:
                    existing_date = datetime.fromisoformat(existing.get('event_time', ''))
                    new_date = datetime.fromisoformat(new_event.event_time)
                    
                    if existing_date.date() == new_date.date():
                        return True, existing
                except:
                    pass
        
        return False, None
    
    def _add_alternate_source(self, event_id: int, source_url: str, channel_info: str):
        """Add alternate source to existing event"""
        try:
            # Get current event
            response = requests.get(f"{self.api_url}/events/{event_id}", timeout=10)
            if response.status_code != 200:
                return False
            
            event_data = response.json().get('event', {})
            
            # Add to alternate sources
            alternate_sources = event_data.get('alternate_sources', [])
            alternate_sources.append({
                'url': source_url,
                'channel': channel_info,
                'added_at': datetime.now().isoformat()
            })
            
            # Update event
            update_response = requests.put(
                f"{self.api_url}/events/{event_id}",
                json={'alternate_sources': alternate_sources},
                timeout=10
            )
            
            return update_response.status_code == 200
        except Exception as e:
            self.logger.error(f"Error adding alternate source: {str(e)}")
            return False
    
    def _create_event(self, event_data: Dict) -> Optional[Dict]:
        """Create event via API"""
        try:
            response = requests.post(
                f"{self.api_url}/events",
                json=event_data,
                timeout=10
            )
            
            if response.status_code in [200, 201]:
                return response.json()
        except Exception as e:
            self.logger.error(f"Error creating event: {str(e)}")
        
        return None
    
    def _approve_event(self, event_id: int) -> bool:
        """Approve event via API"""
        try:
            response = requests.post(
                f"{self.api_url}/events/{event_id}/approve",
                json={'approved_by': 'auto_importer'},
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Error approving event {event_id}: {str(e)}")
            return False


def main():
    """Main function for CLI usage"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Import events from M3U8 playlist')
    parser.add_argument('url', help='M3U8 playlist URL')
    parser.add_argument('--auto-approve', action='store_true', 
                       help='Automatically approve imported events')
    parser.add_argument('--api-url', default='http://localhost:5000/api',
                       help='API URL (default: http://localhost:5000/api)')
    
    args = parser.parse_args()
    
    importer = M3U8EventImporter(api_url=args.api_url)
    results = importer.import_from_url(args.url, auto_approve=args.auto_approve)
    
    print("\n" + "=" * 60)
    print("IMPORT RESULTS")
    print("=" * 60)
    print(f"Total parsed:  {results.get('total_parsed', 0)}")
    print(f"Imported:      {results.get('imported', 0)}")
    print(f"Duplicates:    {results.get('duplicates', 0)}")
    print(f"Errors:        {results.get('errors', 0)}")
    print("=" * 60)
    
    if results.get('event_ids'):
        print(f"\nImported event IDs: {', '.join(map(str, results['event_ids']))}")
    
    return 0 if results.get('success') else 1


if __name__ == '__main__':
    import sys
    sys.exit(main())
