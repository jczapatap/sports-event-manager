#!/usr/bin/env python3
"""
Add Event CLI Tool
Quick tool to add sports events
"""

import sys
import requests
from datetime import datetime
from sports_events import SportType

API_URL = "http://localhost:5000/api"

def print_sports():
    """Print available sport types"""
    print("\nDeportes disponibles:")
    for i, sport in enumerate(SportType, 1):
        print(f"  {i}. {sport.name.title()} ({sport.value})")

def get_input(prompt, default=None):
    """Get user input with optional default"""
    if default:
        response = input(f"{prompt} [{default}]: ").strip()
        return response if response else default
    return input(f"{prompt}: ").strip()

def main():
    print("=" * 60)
    print("AGREGAR EVENTO DEPORTIVO")
    print("=" * 60)
    
    # Sport type
    print_sports()
    sport_choice = int(get_input("\nSelecciona deporte (número)", "1"))
    sport_type = list(SportType)[sport_choice - 1].value
    
    # Event details
    print("\n--- DETALLES DEL EVENTO ---")
    title = get_input("Título del evento")
    league = get_input("Liga/Competencia", "Liga")
    team_home = get_input("Equipo local")
    team_away = get_input("Equipo visitante")
    
    # Date/Time
    print("\n--- FECHA Y HORA ---")
    print("Formato: YYYY-MM-DD HH:MM")
    print("Ejemplo: 2026-01-15 20:00")
    event_datetime = get_input("Fecha y hora del evento")
    
    # Parse datetime
    try:
        dt = datetime.strptime(event_datetime, "%Y-%m-%d %H:%M")
        event_time = dt.isoformat()
    except ValueError:
        print("✗ Formato de fecha inválido")
        return 1
    
    # Stream details
    print("\n--- STREAMING ---")
    stream_url = get_input("URL del stream")
    quality = get_input("Calidad", "HD")
    language = get_input("Idioma", "es")
    
    # Optional backup URL
    backup = get_input("URL de respaldo (opcional, Enter para omitir)", "")
    backup_urls = [backup] if backup else []
    
    # Notes
    notes = get_input("Notas adicionales (opcional)", "")
    
    # Server and Bouquet (optional)
    print("\n--- CONFIGURACIÓN AVANZADA (Opcional) ---")
    server_id = get_input("Server ID (Enter para omitir)", "")
    bouquet_id = get_input("Bouquet ID (Enter para omitir)", "")
    
    # Build event
    event = {
        "title": title,
        "sport_type": sport_type,
        "league": league,
        "team_home": team_home,
        "team_away": team_away,
        "event_time": event_time,
        "stream_url": stream_url,
        "backup_urls": backup_urls,
        "quality": quality,
        "language": language,
        "notes": notes
    }
    
    # Add optional fields
    if server_id:
        event["server_id"] = int(server_id)
    if bouquet_id:
        event["bouquet_id"] = int(bouquet_id)
    
    # Confirm
    print("\n" + "=" * 60)
    print("RESUMEN DEL EVENTO")
    print("=" * 60)
    print(f"Deporte: {sport_type.upper()}")
    print(f"Título: {title}")
    print(f"Equipos: {team_home} vs {team_away}")
    print(f"Liga: {league}")
    print(f"Fecha: {event_datetime}")
    print(f"Stream: {stream_url}")
    print(f"Calidad: {quality} | Idioma: {language}")
    if backup_urls:
        print(f"Backup: {backup_urls[0]}")
    if notes:
        print(f"Notas: {notes}")
    print("=" * 60)
    
    confirm = get_input("\n¿Crear evento? (s/n)", "s").lower()
    
    if confirm != 's':
        print("✗ Cancelado")
        return 0
    
    # Create event
    print("\nCreando evento...")
    try:
        response = requests.post(f"{API_URL}/events", json=event, timeout=10)
        data = response.json()
        
        if data.get('success'):
            print(f"\n✓ ¡Evento creado exitosamente! (ID: {data.get('event_id')})")
            print("\nPuedes verlo en el dashboard:")
            print("→ http://localhost:5000")
            return 0
        else:
            print(f"\n✗ Error: {data.get('error')}")
            return 1
            
    except requests.exceptions.ConnectionError:
        print("\n✗ Error: No se pudo conectar al API")
        print("Asegúrate que el servidor esté corriendo:")
        print("  python3 api_server.py")
        return 1
    except Exception as e:
        print(f"\n✗ Error inesperado: {str(e)}")
        return 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n✗ Cancelado por el usuario")
        sys.exit(0)
