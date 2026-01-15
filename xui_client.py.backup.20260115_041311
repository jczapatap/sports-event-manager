#!/usr/bin/env python3
"""
XUI.ONE API Client Library
Complete client for managing streams, events, and monitoring
"""

import requests
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import urllib3

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class XUIClient:
    """Main API client for XUI.ONE panel"""
    
    def __init__(self, base_url: str, api_key: str, verify_ssl: bool = False):
        """
        Initialize XUI client
        
        Args:
            base_url: Base URL with access code (e.g., https://domain.com/accesscode/)
            api_key: API key for authentication
            verify_ssl: Whether to verify SSL certificates
        """
        self.base_url = base_url.rstrip('/') + '/'
        self.api_key = api_key
        self.verify_ssl = verify_ssl
        self.session = requests.Session()
        self.session.verify = verify_ssl
        
        # Setup logging
        self.logger = logging.getLogger('XUIClient')
    
    def _make_request(self, action: str, method: str = "GET", 
                     data: Optional[Dict] = None, 
                     params: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Make API request
        
        Args:
            action: API action name
            method: HTTP method (GET/POST)
            data: POST data
            params: Additional query parameters
            
        Returns:
            Response dictionary
        """
        url_params = {'api_key': self.api_key, 'action': action}
        if params:
            url_params.update(params)
        
        url = f"{self.base_url}"
        
        try:
            if method.upper() == "GET":
                response = self.session.get(url, params=url_params, timeout=30)
            else:
                response = self.session.post(url, params=url_params, data=data, timeout=30)
            
            response.raise_for_status()
            
            try:
                result = response.json()
                return result
            except json.JSONDecodeError:
                return {
                    'status': 'STATUS_ERROR',
                    'error': 'Invalid JSON response',
                    'raw': response.text[:500]
                }
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"API request failed: {str(e)}")
            return {
                'status': 'STATUS_ERROR',
                'error': str(e)
            }
    
    def _check_response(self, response: Dict) -> bool:
        """Check if API response was successful"""
        return response.get('status') == 'STATUS_SUCCESS'
    
    # ==================== STREAM MANAGEMENT ====================
    
    def get_streams(self, category_id: Optional[int] = None) -> List[Dict]:
        """Get all streams or filter by category"""
        all_streams = []
        page = 1
        per_page = 100  # Get 100 at a time
        
        while True:
            # Try with pagination parameters
            response = self._make_request('get_streams', params={'page': page, 'per_page': per_page})
            
            # Handle both list and object responses
            if isinstance(response, list):
                streams = response
            elif self._check_response(response):
                streams = response.get('data', [])
            else:
                # If no pagination, try without parameters
                if page == 1:
                    response = self._make_request('get_streams')
                    if isinstance(response, list):
                        streams = response
                    elif self._check_response(response):
                        streams = response.get('data', [])
                    else:
                        break
                else:
                    break
            
            if not streams:
                break
                
            all_streams.extend(streams)
            
            # If we got less than per_page, we've reached the end
            if len(streams) < per_page:
                break
                
            page += 1
        
        if category_id:
            all_streams = [s for s in all_streams if s.get('category_id') == str(category_id)]
        
        return all_streams
    
    def get_stream(self, stream_id: int) -> Optional[Dict]:
        """Get specific stream details"""
        response = self._make_request('get_stream', params={'id': stream_id})
        if self._check_response(response):
            return response.get('data', {})
        return None
    
    def create_stream(self, name: str, source: str, category_id: int = 1, 
                     icon: Optional[str] = None, server_id: Optional[int] = None,
                     bouquet_id: Optional[int] = None, **kwargs) -> Optional[Dict]:
        """
        Create new stream
        
        Args:
            name: Stream display name
            source: Stream source URL (can be string or JSON array string)
            category_id: Category ID
            icon: Icon URL
            server_id: Server ID to assign stream to
            bouquet_id: Bouquet ID to add stream to
            **kwargs: Additional stream parameters
            
        Returns:
            Created stream data or None
        """
        # Handle category_name if provided
        if 'category_name' in kwargs:
            cat_name = kwargs.pop('category_name')
            cat_id = self.get_category_by_name(cat_name)
            if cat_id:
                category_id = cat_id
                self.logger.info(f"Using category '{cat_name}' (ID: {category_id})")
        
        # CRITICAL: XUI expects stream_source[] as PHP array
        # We need to send it as multiple tuples with same key name
        
        # Parse source into list
        if isinstance(source, str):
            # Check if it's a JSON string
            try:
                import json as json_module
                source_list = json_module.loads(source)
                if not isinstance(source_list, list):
                    source_list = [source_list]
            except:
                # Plain string URL
                source_list = [source]
        elif isinstance(source, list):
            source_list = source
        else:
            source_list = [str(source)]
        
        # Build data as list of tuples for proper PHP array handling
        # Format: [('key', 'value1'), ('key', 'value2'), ('stream_source[]', 'url1'), ('stream_source[]', 'url2')]
        data = [
            ('stream_display_name', name),
            ('category_id[]', str(category_id)),
        ]
        
        # Add each source URL as separate stream_source[] entry
        for url in source_list:
            data.append(('stream_source[]', url))
        
        if icon:
            data.append(('stream_icon', icon))
        
        # XUI On-Demand Server Selection
        # The panel uses "on_demand" checkbox and server tree selection
        # When server_id is provided, we need to:
        # 1. Enable on_demand mode
        # 2. Send selected servers as array
        # Server assignment - WORKING (server_tree_data from captured POST)
        if server_id:
            import json as json_lib
            server_ids = server_id if isinstance(server_id, list) else [server_id]
            
            # Build jsTree structure
            tree_data = [{
                "id": "source",
                "text": "<strong class='btn btn-success waves-effect waves-light btn-xs'>Online</strong>",
                "icon": "mdi mdi-play",
                "li_attr": {"id": "source"},
                "a_attr": {"href": "#", "id": "source_anchor"},
                "state": {"loaded": True, "opened": True, "selected": False, "disabled": False},
                "data": {}, "parent": "#"
            }]
            
            for sid in server_ids:
                tree_data.append({
                    "id": str(sid), "text": f"Server {sid}",
                    "icon": "mdi mdi-server-network",
                    "li_attr": {"id": str(sid)},
                    "a_attr": {"href": "#", "id": f"{sid}_anchor"},
                    "state": {"loaded": True, "opened": True, "selected": True, "disabled": False},
                    "data": {}, "parent": "source"
                })
            
            data.append(('server_tree_data', json_lib.dumps(tree_data)))
            for sid in server_ids:
                data.append(('on_demand[]', str(sid)))
            
            self.logger.debug(f"Assigned servers: {server_ids}")
        
        if bouquet_id:
            data.append(('bouquets[]', str(bouquet_id)))
        
        # Add any additional parameters
        for key, value in kwargs.items():
            data.append((key, value))
        
        self.logger.debug(f"Creating stream with data: {data}")
        
        response = self._make_request('create_stream', method='POST', data=data)
        if self._check_response(response):
            return response.get('data', {})
        return None
    
    def edit_stream(self, stream_id: int, **kwargs) -> bool:
        """
        Edit existing stream
        
        Args:
            stream_id: Stream ID
            **kwargs: Stream parameters to update
            
        Returns:
            True if successful
        """
        data = {'id': stream_id}
        data.update(kwargs)
        
        response = self._make_request('edit_stream', method='POST', data=data)
        return self._check_response(response)
    
    def delete_stream(self, stream_id: int) -> bool:
        """Delete stream"""
        response = self._make_request('delete_stream', method='POST', 
                                      data={'id': stream_id})
        return self._check_response(response)
    
    def start_stream(self, stream_id: int) -> bool:
        """Start stream encoding"""
        response = self._make_request('start_stream', method='POST', 
                                      data={'id': stream_id})
        return self._check_response(response)
    
    def stop_stream(self, stream_id: int) -> bool:
        """Stop stream encoding"""
        response = self._make_request('stop_stream', method='POST', 
                                      data={'id': stream_id})
        return self._check_response(response)
    
    # ==================== CATEGORY MANAGEMENT ====================
    
    def get_categories(self, category_type: Optional[str] = None) -> List[Dict]:
        """
        Get categories
        
        Args:
            category_type: Filter by type (e.g., 'live', 'movie', 'series')
        """
        response = self._make_request('get_categories')
        
        # Handle both list and object responses
        if isinstance(response, list):
            categories = response
        elif self._check_response(response):
            categories = response.get('data', [])
        else:
            return []
        
        if category_type:
            categories = [c for c in categories if c.get('category_type') == category_type]
        return categories
    
    def get_category_by_name(self, category_name: str):
        """Get category ID by name (case-insensitive)"""
        categories = self.get_categories()
        if not categories:
            return None
        
        category_name_lower = category_name.lower().strip()
        for category in categories:
            cat_name = str(category.get('category_name', '')).lower().strip()
            if cat_name == category_name_lower:
                return int(category.get('category_id', 0))
        
        self.logger.warning(f"Category '{category_name}' not found")
        return None
    
    def create_category(self, name: str, category_type: str = 'live') -> Optional[Dict]:
        """
        Create new category
        
        Args:
            name: Category name
            category_type: Type (live/movie/series)
        """
        data = {
            'category_name': name,
            'category_type': category_type
        }
        
        response = self._make_request('create_category', method='POST', data=data)
        if self._check_response(response):
            return response.get('data', {})
        return None
    
    # ==================== CONNECTION MONITORING ====================
    
    def get_live_connections(self) -> List[Dict]:
        """Get all active live connections"""
        response = self._make_request('live_connections')
        
        # Handle both list and object responses
        if isinstance(response, list):
            return response
        elif self._check_response(response):
            return response.get('data', [])
        return []
    
    def get_stream_connections(self, stream_id: int) -> List[Dict]:
        """Get connections for specific stream"""
        connections = self.get_live_connections()
        return [c for c in connections if c.get('stream_id') == str(stream_id)]
    
    def kill_connection(self, connection_id: int) -> bool:
        """Kill specific connection"""
        response = self._make_request('kill_connection', method='POST',
                                      data={'connection_id': connection_id})
        return self._check_response(response)
    
    # ==================== LOGGING & MONITORING ====================
    
    def get_stream_errors(self, stream_id: Optional[int] = None) -> List[Dict]:
        """Get stream errors/logs"""
        response = self._make_request('stream_errors')
        
        # Handle both list and object responses
        if isinstance(response, list):
            errors = response
        elif self._check_response(response):
            errors = response.get('data', [])
        else:
            return []
        
        if stream_id:
            errors = [e for e in errors if e.get('stream_id') == str(stream_id)]
        return errors
    
    def watch_stream_output(self, stream_id: int) -> Optional[str]:
        """Get stream output/logs"""
        response = self._make_request('watch_output', params={'stream_id': stream_id})
        if self._check_response(response):
            return response.get('data', '')
        return None
    
    def get_server_stats(self, server_id: int = 1) -> Optional[Dict]:
        """Get server statistics"""
        response = self._make_request('get_server_stats', 
                                      params={'server_id': server_id})
        if self._check_response(response):
            return response.get('data', {})
        return None
    
    # ==================== USER/LINE MANAGEMENT ====================
    
    def get_servers(self) -> List[Dict]:
        """Get all available servers"""
        response = self._make_request('get_servers')
        
        if isinstance(response, list):
            return response
        elif self._check_response(response):
            return response.get('data', [])
        return []
    
    def get_bouquets(self) -> List[Dict]:
        """Get all available bouquets"""
        response = self._make_request('get_bouquets')
        
        if isinstance(response, list):
            return response
        elif self._check_response(response):
            return response.get('data', [])
        return []
    
    def get_lines(self) -> List[Dict]:
        """Get all lines/users"""
        response = self._make_request('get_lines')
        
        # Handle both list and object responses
        if isinstance(response, list):
            return response
        elif self._check_response(response):
            return response.get('data', [])
        return []
    
    def create_line(self, username: str, password: str, 
                   package_id: Optional[int] = None, **kwargs) -> Optional[Dict]:
        """
        Create new line/user
        
        Args:
            username: Username
            password: Password
            package_id: Package ID
            **kwargs: Additional line parameters
        """
        data = {
            'username': username,
            'password': password,
        }
        
        if package_id:
            data['package_id'] = package_id
        
        data.update(kwargs)
        
        response = self._make_request('create_line', method='POST', data=data)
        if self._check_response(response):
            return response.get('data', {})
        return None
    
    # ==================== PACKAGE MANAGEMENT ====================
    
    def get_packages(self) -> List[Dict]:
        """Get all packages"""
        response = self._make_request('get_packages')
        
        # Handle both list and object responses
        if isinstance(response, list):
            return response
        elif self._check_response(response):
            return response.get('data', [])
        return []
    
    def get_package(self, package_id: int) -> Optional[Dict]:
        """Get specific package details"""
        packages = self.get_packages()
        for package in packages:
            if package.get('id') == str(package_id):
                return package
        return None


class StreamMonitor:
    """Monitor stream health and status"""
    
    def __init__(self, client: XUIClient):
        self.client = client
        self.logger = logging.getLogger('StreamMonitor')
    
    def check_stream_health(self, stream_id: int) -> Dict[str, Any]:
        """
        Check stream health
        
        Returns:
            Dictionary with health status
        """
        stream = self.client.get_stream(stream_id)
        if not stream:
            return {
                'healthy': False,
                'status': 'not_found',
                'message': 'Stream not found'
            }
        
        # Get connections
        connections = self.client.get_stream_connections(stream_id)
        
        # Get errors
        errors = self.client.get_stream_errors(stream_id)
        recent_errors = [e for e in errors if self._is_recent(e.get('date', ''))]
        
        # Determine health
        is_running = stream.get('pid', '') != ''
        has_errors = len(recent_errors) > 0
        
        health_status = {
            'healthy': is_running and not has_errors,
            'stream_id': stream_id,
            'stream_name': stream.get('stream_display_name', 'Unknown'),
            'is_running': is_running,
            'pid': stream.get('pid', 'N/A'),
            'connections': len(connections),
            'recent_errors': len(recent_errors),
            'status': 'healthy' if (is_running and not has_errors) else 'unhealthy'
        }
        
        if has_errors:
            health_status['error_details'] = recent_errors[:5]
        
        return health_status
    
    def _is_recent(self, date_str: str, hours: int = 1) -> bool:
        """Check if date is within recent hours"""
        try:
            # This is a simple check, adjust based on actual date format
            return True  # Placeholder - implement based on actual date format
        except:
            return False
    
    def monitor_all_streams(self) -> List[Dict[str, Any]]:
        """Monitor all streams and return health report"""
        streams = self.client.get_streams()
        health_reports = []
        
        for stream in streams:
            stream_id = int(stream.get('id', 0))
            if stream_id:
                health = self.check_stream_health(stream_id)
                health_reports.append(health)
        
        return health_reports
