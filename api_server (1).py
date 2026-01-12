#!/usr/bin/env python3
"""
Sports Event Management API
REST API for web dashboard
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import logging
from datetime import datetime
import os

from xui_client import XUIClient
from sports_events import SportsEventManager, SportsEvent, SportType, EventStatus

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('EventAPI')

# Configuration
BASE_URL = "https://89.117.75.43/rnVKrSLe/"
API_KEY = "745A05F3D735ECBAA4B796A37D83376B"

# Initialize clients
xui_client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
event_manager = SportsEventManager(xui_client, storage_file="events.json")

# ==================== EVENT ENDPOINTS ====================

@app.route('/api/events', methods=['GET'])
def get_events():
    """Get all events with optional filtering"""
    status = request.args.get('status')
    sport = request.args.get('sport')
    
    events = list(event_manager.events.values())
    
    # Filter by status
    if status:
        events = [e for e in events if e.status == status]
    
    # Filter by sport
    if sport:
        events = [e for e in events if e.sport_type == sport]
    
    # Sort by event time
    events.sort(key=lambda e: e.event_time, reverse=True)
    
    return jsonify({
        'success': True,
        'count': len(events),
        'events': [e.to_dict() for e in events]
    })

@app.route('/api/events/pending', methods=['GET'])
def get_pending_events():
    """Get pending events"""
    events = event_manager.get_pending_events()
    events.sort(key=lambda e: e.event_time)
    
    return jsonify({
        'success': True,
        'count': len(events),
        'events': [e.to_dict() for e in events]
    })

@app.route('/api/events/live', methods=['GET'])
def get_live_events():
    """Get live events"""
    events = event_manager.get_live_events()
    
    return jsonify({
        'success': True,
        'count': len(events),
        'events': [e.to_dict() for e in events]
    })

@app.route('/api/events/upcoming', methods=['GET'])
def get_upcoming_events():
    """Get upcoming events"""
    hours = int(request.args.get('hours', 24))
    events = event_manager.get_upcoming_events(hours=hours)
    
    return jsonify({
        'success': True,
        'count': len(events),
        'events': [e.to_dict() for e in events]
    })

@app.route('/api/events/<int:event_id>', methods=['GET'])
def get_event(event_id):
    """Get specific event"""
    event = event_manager.events.get(event_id)
    
    if not event:
        return jsonify({'success': False, 'error': 'Event not found'}), 404
    
    return jsonify({
        'success': True,
        'event': event.to_dict()
    })

@app.route('/api/events', methods=['POST'])
def create_event():
    """Create new event"""
    try:
        data = request.get_json()
        
        # Validate required fields
        required = ['title', 'team_home', 'team_away', 'event_time', 'stream_url']
        for field in required:
            if field not in data:
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400
        
        # Create event
        event = SportsEvent(
            title=data['title'],
            sport_type=data.get('sport_type', SportType.FOOTBALL.value),
            league=data.get('league', ''),
            team_home=data['team_home'],
            team_away=data['team_away'],
            event_time=data['event_time'],
            stream_url=data['stream_url'],
            backup_urls=data.get('backup_urls', []),
            quality=data.get('quality', 'HD'),
            language=data.get('language', 'es'),
            notes=data.get('notes', '')
        )
        
        event_id = event_manager.add_event(event)
        
        return jsonify({
            'success': True,
            'event_id': event_id,
            'message': 'Event created successfully'
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating event: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/events/<int:event_id>/approve', methods=['POST'])
def approve_event(event_id):
    """Approve event"""
    try:
        data = request.get_json() or {}
        approved_by = data.get('approved_by', 'admin')
        
        success = event_manager.approve_event(event_id, approved_by)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Event approved and stream created'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to approve event'
            }), 500
            
    except Exception as e:
        logger.error(f"Error approving event: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/events/<int:event_id>/deny', methods=['POST'])
def deny_event(event_id):
    """Deny event"""
    try:
        data = request.get_json() or {}
        reason = data.get('reason', 'No reason provided')
        
        success = event_manager.deny_event(event_id, reason)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Event denied'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to deny event'
            }), 500
            
    except Exception as e:
        logger.error(f"Error denying event: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/events/<int:event_id>/retry', methods=['POST'])
def retry_event(event_id):
    """Retry failed event"""
    try:
        data = request.get_json() or {}
        new_url = data.get('stream_url')
        
        success = event_manager.retry_failed_event(event_id, new_url)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Event reset for retry'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to retry event'
            }), 500
            
    except Exception as e:
        logger.error(f"Error retrying event: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/events/<int:event_id>/start', methods=['POST'])
def start_event(event_id):
    """Manually start event stream"""
    try:
        success = event_manager.start_event_stream(event_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Stream started'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to start stream'
            }), 500
            
    except Exception as e:
        logger.error(f"Error starting event: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/events/<int:event_id>/stop', methods=['POST'])
def stop_event(event_id):
    """Manually stop event stream"""
    try:
        success = event_manager.stop_event_stream(event_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Stream stopped'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to stop stream'
            }), 500
            
    except Exception as e:
        logger.error(f"Error stopping event: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ==================== MONITORING ENDPOINTS ====================

@app.route('/api/monitor/live', methods=['GET'])
def monitor_live():
    """Monitor all live events"""
    try:
        reports = event_manager.monitor_live_events()
        
        healthy_count = sum(1 for r in reports if r.get('healthy'))
        
        return jsonify({
            'success': True,
            'total': len(reports),
            'healthy': healthy_count,
            'unhealthy': len(reports) - healthy_count,
            'reports': reports
        })
        
    except Exception as e:
        logger.error(f"Error monitoring: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/monitor/stream/<int:stream_id>', methods=['GET'])
def monitor_stream(stream_id):
    """Monitor specific stream"""
    try:
        health = event_manager.monitor.check_stream_health(stream_id)
        
        return jsonify({
            'success': True,
            'health': health
        })
        
    except Exception as e:
        logger.error(f"Error monitoring stream: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ==================== STATS ENDPOINTS ====================

@app.route('/api/stats/summary', methods=['GET'])
def get_stats_summary():
    """Get summary statistics"""
    try:
        all_events = list(event_manager.events.values())
        
        stats = {
            'total_events': len(all_events),
            'by_status': {},
            'by_sport': {},
            'pending': len(event_manager.get_pending_events()),
            'live': len(event_manager.get_live_events()),
            'upcoming_24h': len(event_manager.get_upcoming_events(hours=24))
        }
        
        # Count by status
        for event in all_events:
            status = event.status
            stats['by_status'][status] = stats['by_status'].get(status, 0) + 1
        
        # Count by sport
        for event in all_events:
            sport = event.sport_type
            stats['by_sport'][sport] = stats['by_sport'].get(sport, 0) + 1
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ==================== SYSTEM ENDPOINTS ====================

@app.route('/api/system/health', methods=['GET'])
def system_health():
    """Check system health"""
    try:
        # Test XUI connection
        packages = xui_client.get_packages()
        xui_connected = packages is not None
        
        return jsonify({
            'success': True,
            'xui_connected': xui_connected,
            'events_loaded': len(event_manager.events),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/sports', methods=['GET'])
def get_sports():
    """Get available sport types"""
    sports = [
        {'value': sport.value, 'name': sport.name.title()}
        for sport in SportType
    ]
    
    return jsonify({
        'success': True,
        'sports': sports
    })

@app.route('/api/servers', methods=['GET'])
def get_servers():
    """Get available servers"""
    try:
        servers = xui_client.get_servers()
        return jsonify({
            'success': True,
            'servers': servers
        })
    except Exception as e:
        logger.error(f"Error getting servers: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/bouquets', methods=['GET'])
def get_bouquets():
    """Get available bouquets"""
    try:
        bouquets = xui_client.get_bouquets()
        return jsonify({
            'success': True,
            'bouquets': bouquets
        })
    except Exception as e:
        logger.error(f"Error getting bouquets: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ==================== SERVE FRONTEND ====================

@app.route('/')
def serve_frontend():
    """Serve frontend index.html"""
    try:
        return send_from_directory('static', 'index.html')
    except Exception as e:
        # Fallback: return inline HTML if static file not found
        return """<!DOCTYPE html>
<html><head><title>Sports Event Manager</title></head>
<body><h1>Dashboard Loading Error</h1>
<p>Static files not found. Please check:</p>
<ul>
<li>Verify /opt/sports-event-manager/static/index.html exists</li>
<li>Run: ls -la /opt/sports-event-manager/static/</li>
</ul></body></html>""", 500

@app.route('/<path:path>')
def serve_static(path):
    """Serve static files"""
    return send_from_directory('static', path)

# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return jsonify({'success': False, 'error': 'Not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'error': 'Internal server error'}), 500

# ==================== MAIN ====================

if __name__ == '__main__':
    # Create static directory if it doesn't exist
    os.makedirs('static', exist_ok=True)
    
    logger.info("Starting Sports Event Management API")
    logger.info(f"Events loaded: {len(event_manager.events)}")
    
    # Run Flask app
    app.run(host='0.0.0.0', port=5000, debug=False)
