#!/usr/bin/env python3
"""
Event Cleanup Utility
Remove invalid/bad events from the system
"""

import json
import sys
import re
from datetime import datetime

def load_events():
    """Load events from JSON"""
    try:
        with open('events.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading events: {e}")
        return None

def save_events(data):
    """Save events to JSON"""
    try:
        with open('events.json', 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print("✓ Events saved successfully")
        return True
    except Exception as e:
        print(f"✗ Error saving events: {e}")
        return False

def is_channel_name(team_name):
    """Check if team name is actually a channel name"""
    channel_keywords = [
        'CHANNEL', 'SPORTS', 'SKY', 'FOX', 'ESPN', 'HBO', 'ONE',
        'NETWORK', 'TV', 'HD', 'SD', '4K', 'PLUS', 'PREMIER',
        'CABLE', 'STREAMING'
    ]
    
    team_upper = team_name.upper()
    
    # Check if it's exactly a channel keyword
    if team_upper in channel_keywords:
        return True
    
    # Check if it contains multiple channel keywords
    count = sum(1 for keyword in channel_keywords if keyword in team_upper)
    if count >= 2:
        return True
    
    return False

def is_valid_event(event):
    """Check if event is valid (not a channel)"""
    team_home = event.get('team_home', '')
    team_away = event.get('team_away', '')
    
    # Check if teams are identical
    if team_home.upper() == team_away.upper():
        return False, f"Identical teams: {team_home} vs {team_away}"
    
    # Check if team names are channel names
    if is_channel_name(team_home):
        return False, f"Home team is channel name: {team_home}"
    
    if is_channel_name(team_away):
        return False, f"Away team is channel name: {team_away}"
    
    # Check if team names are too generic
    generic_names = ['OCCER', 'ENNIS', 'TENNI', 'SOCCER', 'TENNIS', 'SPORTS']
    if team_home.upper() in generic_names or team_away.upper() in generic_names:
        return False, f"Generic team name: {team_home} vs {team_away}"
    
    # Check for "vs" in team name (parsing error)
    if ' vs ' in team_home.lower() or ' vs ' in team_away.lower():
        return False, f"'vs' in team name: {team_home} vs {team_away}"
    
    return True, "Valid"

def cleanup_events(dry_run=True):
    """Clean up invalid events"""
    data = load_events()
    if not data:
        return
    
    events = data.get('events', {})
    
    print("=" * 70)
    print("EVENT CLEANUP UTILITY")
    print("=" * 70)
    print(f"\nTotal events: {len(events)}")
    print(f"Mode: {'DRY RUN (no changes)' if dry_run else 'ACTIVE (will delete)'}\n")
    
    to_delete = []
    valid_count = 0
    
    print("Analyzing events...\n")
    
    for event_id, event in events.items():
        title = event.get('title', 'No title')
        team_home = event.get('team_home', '')
        team_away = event.get('team_away', '')
        
        valid, reason = is_valid_event(event)
        
        if not valid:
            to_delete.append(event_id)
            print(f"❌ INVALID: {title}")
            print(f"   Teams: {team_home} vs {team_away}")
            print(f"   Reason: {reason}")
            print(f"   ID: {event_id}\n")
        else:
            valid_count += 1
    
    print("=" * 70)
    print(f"\nResults:")
    print(f"  Valid events:   {valid_count}")
    print(f"  Invalid events: {len(to_delete)}")
    print("=" * 70)
    
    if not to_delete:
        print("\n✓ No invalid events found. Database is clean!")
        return
    
    if dry_run:
        print("\n⚠ DRY RUN MODE - No changes made")
        print("\nTo actually delete these events, run:")
        print("  python3 cleanup_events.py --delete")
    else:
        print("\n⚠ DELETING invalid events...")
        
        for event_id in to_delete:
            del events[event_id]
        
        data['events'] = events
        data['updated_at'] = datetime.now().isoformat()
        
        if save_events(data):
            print(f"\n✓ Deleted {len(to_delete)} invalid events")
            print("✓ Database cleaned successfully")
            print("\nRestart API to apply changes:")
            print("  systemctl restart sports-api.service")
        else:
            print("\n✗ Failed to save changes")

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Clean up invalid events')
    parser.add_argument('--delete', action='store_true',
                       help='Actually delete events (default is dry-run)')
    parser.add_argument('--delete-all-pending', action='store_true',
                       help='Delete ALL pending events')
    
    args = parser.parse_args()
    
    if args.delete_all_pending:
        data = load_events()
        if not data:
            return
        
        events = data.get('events', {})
        pending = [k for k, v in events.items() if v.get('status') == 'pending']
        
        print(f"Found {len(pending)} pending events")
        
        if pending and input("Delete ALL pending events? (yes/no): ").lower() == 'yes':
            for event_id in pending:
                del events[event_id]
            data['events'] = events
            if save_events(data):
                print(f"✓ Deleted {len(pending)} pending events")
    else:
        cleanup_events(dry_run=not args.delete)

if __name__ == '__main__':
    main()
