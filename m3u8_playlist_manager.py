#!/usr/bin/env python3
"""
M3U8 Playlist Manager
Manages multiple M3U8 playlists for import
"""

import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
import time

@dataclass
class M3U8Playlist:
    """M3U8 Playlist configuration"""
    id: int
    name: str
    url: str
    enabled: bool = True
    auto_import: bool = False
    auto_approve: bool = False
    import_time: str = "06:00"  # HH:MM format
    last_import: Optional[str] = None
    total_imported: int = 0
    created_at: str = ""
    notes: str = ""
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'M3U8Playlist':
        """Create from dictionary"""
        return cls(**data)


class M3U8PlaylistManager:
    """Manager for M3U8 playlists"""
    
    def __init__(self, storage_file: str = "m3u8_playlists.json"):
        self.storage_file = storage_file
        self.playlists: Dict[int, M3U8Playlist] = {}
        self.next_id = 1
        
        self.logger = logging.getLogger('M3U8PlaylistManager')
        
        # Load existing playlists
        self.load_playlists()
    
    def load_playlists(self):
        """Load playlists from storage"""
        try:
            with open(self.storage_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.playlists = {
                    int(k): M3U8Playlist.from_dict(v)
                    for k, v in data.get('playlists', {}).items()
                }
                self.next_id = data.get('next_id', 1)
            self.logger.info(f"Loaded {len(self.playlists)} playlists")
        except FileNotFoundError:
            self.logger.info("No existing playlists file")
        except Exception as e:
            self.logger.error(f"Error loading playlists: {str(e)}")
    
    def save_playlists(self):
        """Save playlists to storage"""
        try:
            data = {
                'playlists': {k: v.to_dict() for k, v in self.playlists.items()},
                'next_id': self.next_id,
                'updated_at': datetime.now().isoformat()
            }
            with open(self.storage_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Saved {len(self.playlists)} playlists")
        except Exception as e:
            self.logger.error(f"Error saving playlists: {str(e)}")
    
    def add_playlist(self, name: str, url: str, **kwargs) -> M3U8Playlist:
        """Add new playlist"""
        playlist = M3U8Playlist(
            id=int(time.time()),  # Use timestamp as ID like events
            name=name,
            url=url,
            **kwargs
        )
        
        self.playlists[playlist.id] = playlist
        self.next_id = int(time.time()) + 1
        self.save_playlists()
        
        self.logger.info(f"Added playlist: {name} (ID: {playlist.id})")
        return playlist
    
    def update_playlist(self, playlist_id: int, **kwargs) -> bool:
        """Update playlist"""
        playlist = self.playlists.get(playlist_id)
        if not playlist:
            return False
        
        for key, value in kwargs.items():
            if hasattr(playlist, key):
                setattr(playlist, key, value)
        
        self.save_playlists()
        self.logger.info(f"Updated playlist {playlist_id}")
        return True
    
    def delete_playlist(self, playlist_id: int) -> bool:
        """Delete playlist"""
        if playlist_id in self.playlists:
            del self.playlists[playlist_id]
            self.save_playlists()
            self.logger.info(f"Deleted playlist {playlist_id}")
            return True
        return False
    
    def get_playlist(self, playlist_id: int) -> Optional[M3U8Playlist]:
        """Get specific playlist"""
        return self.playlists.get(playlist_id)
    
    def get_all_playlists(self) -> List[M3U8Playlist]:
        """Get all playlists"""
        return list(self.playlists.values())
    
    def get_enabled_playlists(self) -> List[M3U8Playlist]:
        """Get enabled playlists"""
        return [p for p in self.playlists.values() if p.enabled]
    
    def get_auto_import_playlists(self) -> List[M3U8Playlist]:
        """Get playlists with auto-import enabled"""
        return [p for p in self.playlists.values() if p.enabled and p.auto_import]
    
    def record_import(self, playlist_id: int, imported_count: int):
        """Record successful import"""
        playlist = self.playlists.get(playlist_id)
        if playlist:
            playlist.last_import = datetime.now().isoformat()
            playlist.total_imported += imported_count
            self.save_playlists()
