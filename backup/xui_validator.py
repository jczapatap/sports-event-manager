#!/usr/bin/env python3
"""
XUI.ONE API Validator
Validates connection and credentials for the XUI.ONE panel
"""

import requests
import json
from datetime import datetime
import urllib3

# Disable SSL warnings for self-signed certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class XUIValidator:
    def __init__(self):
        # API Configuration from your credentials
        self.base_url = "https://89.117.75.43/rnVKrSLe/"
        self.api_key = "745A05F3D735ECBAA4B796A37D83376B"
        self.server_ip = "89.117.75.43"
        
    def test_connection(self):
        """Test basic connectivity to the server"""
        print("=" * 60)
        print("XUI.ONE API CONNECTION VALIDATOR")
        print("=" * 60)
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Testing connection...")
        print(f"Server: {self.server_ip}")
        print(f"Base URL: {self.base_url}")
        
        try:
            # Simple ping test
            response = requests.get(f"https://{self.server_ip}", 
                                   timeout=10, 
                                   verify=False)
            print(f"✓ Server is reachable (Status: {response.status_code})")
            return True
        except requests.exceptions.RequestException as e:
            print(f"✗ Connection failed: {str(e)}")
            return False
    
    def test_api_endpoint(self, action, method="GET", data=None):
        """Test a specific API endpoint"""
        url = f"{self.base_url}?api_key={self.api_key}&action={action}"
        
        try:
            if method == "GET":
                response = requests.get(url, timeout=15, verify=False)
            else:
                response = requests.post(url, data=data, timeout=15, verify=False)
            
            return {
                'success': True,
                'status_code': response.status_code,
                'data': response.json() if response.text else None,
                'raw': response.text[:500] if response.text else None
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': str(e)
            }
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f"JSON Decode Error: {str(e)}",
                'raw': response.text[:500] if 'response' in locals() else None
            }
    
    def validate_api_access(self):
        """Validate API access with multiple test calls"""
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Validating API access...")
        
        # Test endpoints in order of importance
        tests = [
            ("user_info", "GET", "Get user/admin info"),
            ("get_packages", "GET", "List packages"),
            ("get_streams", "GET", "List streams"),
            ("get_categories", "GET", "List categories"),
            ("get_lines", "GET", "List lines/users"),
        ]
        
        results = []
        
        for action, method, description in tests:
            print(f"\n  Testing: {description} ({action})...")
            result = self.test_api_endpoint(action, method)
            
            if result['success']:
                status = result.get('data', {}).get('status', 'UNKNOWN')
                
                if status == 'STATUS_SUCCESS':
                    print(f"  ✓ {description}: SUCCESS")
                    if 'data' in result.get('data', {}):
                        data_preview = result['data']['data']
                        if isinstance(data_preview, list):
                            print(f"    → Returned {len(data_preview)} items")
                        elif isinstance(data_preview, dict):
                            print(f"    → Returned data object with {len(data_preview)} fields")
                else:
                    print(f"  ⚠ {description}: {status}")
                    if result.get('data'):
                        print(f"    → Response: {json.dumps(result['data'], indent=4)[:200]}")
                
                results.append({
                    'action': action,
                    'description': description,
                    'success': True,
                    'status': status
                })
            else:
                print(f"  ✗ {description}: FAILED")
                print(f"    → Error: {result.get('error', 'Unknown error')}")
                if result.get('raw'):
                    print(f"    → Raw response: {result['raw']}")
                
                results.append({
                    'action': action,
                    'description': description,
                    'success': False,
                    'error': result.get('error')
                })
        
        return results
    
    def get_system_info(self):
        """Get detailed system information"""
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Fetching system information...")
        
        # Try to get settings/stats
        info_calls = [
            ("get_settings", "System Settings"),
            ("get_servers", "Server List"),
        ]
        
        system_info = {}
        
        for action, label in info_calls:
            result = self.test_api_endpoint(action)
            if result['success'] and result.get('data', {}).get('status') == 'STATUS_SUCCESS':
                system_info[action] = result['data'].get('data', {})
                print(f"  ✓ {label}: Retrieved")
            else:
                print(f"  ⚠ {label}: Not available")
        
        return system_info
    
    def run_full_validation(self):
        """Run complete validation suite"""
        print("\n" + "=" * 60)
        print("STARTING FULL VALIDATION")
        print("=" * 60)
        
        # Step 1: Test connection
        if not self.test_connection():
            print("\n✗ VALIDATION FAILED: Cannot reach server")
            return False
        
        # Step 2: Test API endpoints
        api_results = self.validate_api_access()
        
        # Step 3: Get system info
        system_info = self.get_system_info()
        
        # Summary
        print("\n" + "=" * 60)
        print("VALIDATION SUMMARY")
        print("=" * 60)
        
        successful_tests = sum(1 for r in api_results if r['success'] and r.get('status') == 'STATUS_SUCCESS')
        total_tests = len(api_results)
        
        print(f"\nAPI Tests: {successful_tests}/{total_tests} successful")
        
        if successful_tests > 0:
            print("\n✓ API CONNECTION VALIDATED!")
            print("\nYour panel is ready for:")
            print("  • Stream management")
            print("  • User/line management")
            print("  • Event automation")
            print("  • Monitoring system")
            
            if system_info:
                print(f"\nSystem info retrieved: {len(system_info)} components")
            
            return True
        else:
            print("\n✗ API VALIDATION FAILED")
            print("\nPossible issues:")
            print("  • API key may be incorrect")
            print("  • Access code may be wrong")
            print("  • API may not be enabled on panel")
            print("  • Network/firewall issues")
            return False

def main():
    validator = XUIValidator()
    success = validator.run_full_validation()
    
    print("\n" + "=" * 60)
    if success:
        print("STATUS: READY TO PROCEED ✓")
        print("\nNext steps:")
        print("1. Create API client library")
        print("2. Build stream monitoring system")
        print("3. Implement event automation")
        print("4. Deploy web dashboard")
    else:
        print("STATUS: VALIDATION FAILED ✗")
        print("\nPlease check your credentials and panel configuration")
    print("=" * 60 + "\n")
    
    return 0 if success else 1

if __name__ == "__main__":
    exit(main())
