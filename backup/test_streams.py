#!/usr/bin/env python3
"""
Stream Test & Monitor Tool
Test stream creation and monitor existing streams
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

def test_stream_creation():
    """Test creating a stream and capturing its ID"""
    print_header("PRUEBA DE CREACIÓN DE STREAM")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    print("\nCreando stream de prueba...")
    stream = client.create_stream(
        name="[TEST] Stream de Prueba",
        source="http://example.com/test.m3u8",
        category_id=1,
        icon="http://example.com/icon.png"
    )
    
    if stream:
        print(f"\n✓ Stream creado exitosamente!")
        print(f"\nDetalles del stream:")
        print(json.dumps(stream, indent=2))
        
        stream_id = stream.get('id') or stream.get('stream_id')
        if stream_id:
            print(f"\n✓ ID capturado: {stream_id}")
            return stream_id
        else:
            print("\n⚠ Advertencia: No se pudo extraer el ID del stream")
            print("Respuesta completa:", stream)
    else:
        print("\n✗ Error al crear stream")
    
    return None

def list_all_streams():
    """List all existing streams"""
    print_header("LISTA DE TODOS LOS STREAMS")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    streams = client.get_streams()
    
    if not streams:
        print("\n⚠ No hay streams o no se pudieron obtener")
        return
    
    print(f"\nTotal de streams: {len(streams)}")
    print("\n" + "-" * 60)
    
    for i, stream in enumerate(streams, 1):
        stream_id = stream.get('id', 'N/A')
        name = stream.get('stream_display_name', 'Sin nombre')
        enabled = stream.get('enabled', '0')
        category = stream.get('category_id', 'N/A')
        
        status = "🟢 Activo" if enabled == '1' else "🔴 Inactivo"
        
        print(f"\n{i}. ID: {stream_id}")
        print(f"   Nombre: {name}")
        print(f"   Estado: {status}")
        print(f"   Categoría: {category}")

def get_stream_details(stream_id):
    """Get detailed information about a specific stream"""
    print_header(f"DETALLES DEL STREAM ID: {stream_id}")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    stream = client.get_stream(stream_id)
    
    if stream:
        print("\nInformación completa:")
        print(json.dumps(stream, indent=2))
    else:
        print(f"\n✗ No se pudo obtener información del stream {stream_id}")

def test_stream_controls(stream_id):
    """Test starting and stopping a stream"""
    print_header(f"PRUEBA DE CONTROLES - STREAM ID: {stream_id}")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    print("\nIniciando stream...")
    if client.start_stream(stream_id):
        print("✓ Stream iniciado correctamente")
    else:
        print("✗ Error al iniciar stream")
    
    print("\nEsperando 3 segundos...")
    import time
    time.sleep(3)
    
    print("\nDetieniendo stream...")
    if client.stop_stream(stream_id):
        print("✓ Stream detenido correctamente")
    else:
        print("✗ Error al detener stream")

def monitor_stream_health(stream_id):
    """Monitor stream health and connections"""
    print_header(f"MONITOREO DE SALUD - STREAM ID: {stream_id}")
    
    client = XUIClient(base_url=BASE_URL, api_key=API_KEY, verify_ssl=False)
    
    from xui_client import StreamMonitor
    monitor = StreamMonitor(client)
    
    print("\nObteniendo estado de salud...")
    health = monitor.check_stream_health(stream_id)
    
    print("\nResultado:")
    print(json.dumps(health, indent=2))
    
    if health.get('healthy'):
        print("\n✓ Stream está saludable")
    else:
        print("\n⚠ Stream tiene problemas")

def interactive_menu():
    """Interactive menu for testing"""
    while True:
        print_header("HERRAMIENTA DE PRUEBA DE STREAMS")
        print("\n1. Listar todos los streams")
        print("2. Crear stream de prueba")
        print("3. Ver detalles de un stream")
        print("4. Probar controles de stream (iniciar/detener)")
        print("5. Monitorear salud de stream")
        print("6. Salir")
        
        choice = input("\nSelecciona una opción: ").strip()
        
        if choice == '1':
            list_all_streams()
        
        elif choice == '2':
            stream_id = test_stream_creation()
            if stream_id:
                input("\nPresiona Enter para continuar...")
        
        elif choice == '3':
            stream_id = input("Ingresa el ID del stream: ").strip()
            if stream_id:
                get_stream_details(int(stream_id))
            input("\nPresiona Enter para continuar...")
        
        elif choice == '4':
            stream_id = input("Ingresa el ID del stream: ").strip()
            if stream_id:
                test_stream_controls(int(stream_id))
            input("\nPresiona Enter para continuar...")
        
        elif choice == '5':
            stream_id = input("Ingresa el ID del stream: ").strip()
            if stream_id:
                monitor_stream_health(int(stream_id))
            input("\nPresiona Enter para continuar...")
        
        elif choice == '6':
            print("\n¡Hasta luego!")
            break
        
        else:
            print("\n✗ Opción inválida")

def main():
    print_header("HERRAMIENTA DE PRUEBA Y MONITOREO DE STREAMS")
    print("\nEsta herramienta te permite:")
    print("  • Ver todos los streams existentes")
    print("  • Crear streams de prueba")
    print("  • Verificar que los IDs se capturen correctamente")
    print("  • Probar controles de streams")
    print("  • Monitorear salud de streams")
    
    if len(sys.argv) > 1:
        if sys.argv[1] == 'list':
            list_all_streams()
        elif sys.argv[1] == 'create':
            test_stream_creation()
        elif sys.argv[1] == 'details' and len(sys.argv) > 2:
            get_stream_details(int(sys.argv[2]))
        else:
            print("\nUso:")
            print("  python3 test_streams.py           # Modo interactivo")
            print("  python3 test_streams.py list      # Listar streams")
            print("  python3 test_streams.py create    # Crear stream prueba")
            print("  python3 test_streams.py details <id>  # Ver detalles")
    else:
        interactive_menu()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n✗ Interrumpido por el usuario")
        sys.exit(0)
