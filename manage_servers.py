#!/usr/bin/env python3
"""
Server & Bouquet Manager
List and manage servers and bouquets in XUI panel
"""

import sys
import json
from xui_client import XUIClient

# Configuration
BASE_URL = "https://89.117.75.43/rnVKrSLe/"
API_KEY = "745A05F3D735ECBAA4B796A37D83376B"

def print_header(text):
    print("\n" + "=" * 60)
    print(text)
    print("=" * 60)

def list_servers():
    """List all available servers"""
    print_header("SERVIDORES DISPONIBLES")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    servers = client.get_servers()
    
    if not servers:
        print("\n⚠ No se pudieron obtener servidores")
        return
    
    print(f"\nTotal de servidores: {len(servers)}")
    print("\n" + "-" * 60)
    
    for server in servers:
        server_id = server.get('id', server.get('server_id', 'N/A'))
        name = server.get('server_name', 'Sin nombre')
        ip = server.get('server_ip', 'N/A')
        status = server.get('status', 'unknown')
        
        status_icon = "🟢" if status == 'active' or status == '1' else "🔴"
        
        print(f"\n{status_icon} ID: {server_id}")
        print(f"   Nombre: {name}")
        print(f"   IP: {ip}")
        print(f"   Estado: {status}")

def list_bouquets():
    """List all available bouquets"""
    print_header("BOUQUETS DISPONIBLES")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    bouquets = client.get_bouquets()
    
    if not bouquets:
        print("\n⚠ No se pudieron obtener bouquets")
        return
    
    print(f"\nTotal de bouquets: {len(bouquets)}")
    print("\n" + "-" * 60)
    
    for bouquet in bouquets:
        bouquet_id = bouquet.get('id', bouquet.get('bouquet_id', 'N/A'))
        name = bouquet.get('bouquet_name', 'Sin nombre')
        channels = bouquet.get('bouquet_channels', bouquet.get('streams', []))
        
        if isinstance(channels, list):
            channel_count = len(channels)
        else:
            channel_count = 0
        
        print(f"\n📺 ID: {bouquet_id}")
        print(f"   Nombre: {name}")
        print(f"   Canales: {channel_count}")

def get_server_details(server_id):
    """Get detailed information about a server"""
    print_header(f"DETALLES DEL SERVIDOR ID: {server_id}")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    # Get server stats
    stats = client.get_server_stats(server_id)
    
    if stats:
        print("\nEstadísticas del servidor:")
        print(json.dumps(stats, indent=2))
    else:
        print(f"\n⚠ No se pudieron obtener estadísticas del servidor {server_id}")

def interactive_menu():
    """Interactive menu"""
    while True:
        print_header("GESTOR DE SERVIDORES Y BOUQUETS")
        print("\n1. Listar servidores")
        print("2. Listar bouquets")
        print("3. Ver detalles de servidor")
        print("4. Exportar configuración")
        print("5. Salir")
        
        choice = input("\nSelecciona una opción: ").strip()
        
        if choice == '1':
            list_servers()
            input("\nPresiona Enter para continuar...")
        
        elif choice == '2':
            list_bouquets()
            input("\nPresiona Enter para continuar...")
        
        elif choice == '3':
            server_id = input("Ingresa el ID del servidor: ").strip()
            if server_id:
                get_server_details(int(server_id))
            input("\nPresiona Enter para continuar...")
        
        elif choice == '4':
            export_config()
            input("\nPresiona Enter para continuar...")
        
        elif choice == '5':
            print("\n¡Hasta luego!")
            break
        
        else:
            print("\n✗ Opción inválida")

def export_config():
    """Export server and bouquet configuration to JSON"""
    print_header("EXPORTAR CONFIGURACIÓN")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    print("\nObteniendo servidores...")
    servers = client.get_servers()
    
    print("Obteniendo bouquets...")
    bouquets = client.get_bouquets()
    
    config = {
        'servers': servers,
        'bouquets': bouquets,
        'total_servers': len(servers) if servers else 0,
        'total_bouquets': len(bouquets) if bouquets else 0
    }
    
    filename = 'xui_config.json'
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    print(f"\n✓ Configuración exportada a: {filename}")
    print(f"   Servidores: {config['total_servers']}")
    print(f"   Bouquets: {config['total_bouquets']}")

def show_usage():
    """Show usage examples"""
    print("\nUso:")
    print("  python3 manage_servers.py                 # Modo interactivo")
    print("  python3 manage_servers.py servers         # Listar servidores")
    print("  python3 manage_servers.py bouquets        # Listar bouquets")
    print("  python3 manage_servers.py export          # Exportar config")
    print("  python3 manage_servers.py stats <id>      # Ver stats de servidor")
    print("\nEjemplos:")
    print("  python3 manage_servers.py servers")
    print("  python3 manage_servers.py stats 1")

def main():
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'servers':
            list_servers()
        elif command == 'bouquets':
            list_bouquets()
        elif command == 'export':
            export_config()
        elif command == 'stats' and len(sys.argv) > 2:
            get_server_details(int(sys.argv[2]))
        elif command in ['help', '-h', '--help']:
            show_usage()
        else:
            print(f"✗ Comando desconocido: {command}")
            show_usage()
    else:
        interactive_menu()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✗ Interrumpido por el usuario")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        sys.exit(1)
