#!/usr/bin/env python3
"""
Inspect XUI Edit Stream Page
Fetches the HTML of edit stream page to see actual field names used
"""

import requests
import re
from bs4 import BeautifulSoup
import urllib3
urllib3.disable_warnings()

# XUI Panel credentials
XUI_PANEL_URL = "https://89.117.75.43/superadmin"
XUI_USERNAME = "adminduran"
XUI_PASSWORD = "chopotoro327@#"

def login_to_panel():
    """Login to XUI panel and return session"""
    session = requests.Session()
    session.verify = False
    
    # Get login page
    response = session.get(f"{XUI_PANEL_URL}/login.php")
    
    # Login
    login_data = {
        'username': XUI_USERNAME,
        'password': XUI_PASSWORD
    }
    
    response = session.post(f"{XUI_PANEL_URL}/login.php", data=login_data)
    
    if 'dashboard' in response.url or response.status_code == 200:
        print("✓ Logged in successfully")
        return session
    else:
        print("✗ Login failed")
        return None

def get_stream_edit_page(session, stream_id):
    """Fetch edit stream page HTML"""
    url = f"{XUI_PANEL_URL}/streams.php?id={stream_id}"
    
    response = session.get(url)
    
    if response.status_code == 200:
        return response.text
    return None

def analyze_server_fields(html):
    """Analyze HTML to find server-related input fields"""
    soup = BeautifulSoup(html, 'html.parser')
    
    print("\n" + "=" * 70)
    print("SERVER-RELATED FIELDS IN EDIT STREAM PAGE")
    print("=" * 70)
    print()
    
    # Find all inputs with 'server' in name or id
    server_inputs = []
    
    for input_tag in soup.find_all(['input', 'select', 'textarea']):
        name = input_tag.get('name', '')
        id_attr = input_tag.get('id', '')
        input_type = input_tag.get('type', input_tag.name)
        value = input_tag.get('value', '')
        
        if 'server' in name.lower() or 'server' in id_attr.lower():
            server_inputs.append({
                'tag': input_tag.name,
                'type': input_type,
                'name': name,
                'id': id_attr,
                'value': value
            })
    
    if server_inputs:
        print("Found server-related fields:")
        for field in server_inputs:
            print(f"\n  Field:")
            print(f"    Tag: {field['tag']}")
            print(f"    Type: {field['type']}")
            print(f"    Name: {field['name']}")
            print(f"    ID: {field['id']}")
            if field['value']:
                print(f"    Value: {field['value']}")
    else:
        print("No obvious server fields found with 'server' in name/id")
    
    # Look for checkboxes or tree structures
    print("\n" + "=" * 70)
    print("LOOKING FOR SERVER TREE / CHECKBOXES")
    print("=" * 70)
    print()
    
    # Find divs/sections related to servers
    server_sections = soup.find_all(['div', 'section'], 
                                   string=re.compile(r'server', re.IGNORECASE))
    
    for section in server_sections[:5]:  # First 5 matches
        print(f"Found section: {section.name}")
        print(f"  Text: {section.get_text()[:100]}")
        
        # Look for checkboxes within
        checkboxes = section.find_all('input', {'type': 'checkbox'})
        if checkboxes:
            print(f"  Checkboxes found: {len(checkboxes)}")
            for cb in checkboxes[:3]:
                print(f"    - Name: {cb.get('name')}, ID: {cb.get('id')}, Value: {cb.get('value')}")
    
    # Look for 'on_demand' checkbox
    print("\n" + "=" * 70)
    print("ON-DEMAND CHECKBOX")
    print("=" * 70)
    print()
    
    on_demand = soup.find('input', {'name': re.compile(r'on.?demand', re.IGNORECASE)})
    if on_demand:
        print("Found on_demand checkbox:")
        print(f"  Name: {on_demand.get('name')}")
        print(f"  ID: {on_demand.get('id')}")
        print(f"  Checked: {on_demand.has_attr('checked')}")
    else:
        print("No on_demand checkbox found")
    
    # Save HTML for manual inspection
    with open('/tmp/stream_edit_page.html', 'w') as f:
        f.write(html)
    print("\n✓ Full HTML saved to: /tmp/stream_edit_page.html")

def main():
    print("=" * 70)
    print("XUI EDIT STREAM PAGE INSPECTOR")
    print("=" * 70)
    print()
    
    # Login
    session = login_to_panel()
    if not session:
        return
    
    # Get a test stream ID
    stream_id = input("\nEnter stream ID to inspect (e.g., 827638): ").strip()
    
    if not stream_id:
        stream_id = "827638"  # Default from our test
    
    print(f"\nFetching edit page for stream {stream_id}...")
    
    html = get_stream_edit_page(session, stream_id)
    
    if html:
        print("✓ Got HTML")
        analyze_server_fields(html)
    else:
        print("✗ Failed to get HTML")

if __name__ == '__main__':
    main()
