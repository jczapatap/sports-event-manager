# 🚀 Guía Rápida de Inicio

## Instalación Express (5 minutos)

### 1. Conectar al VPS
```bash
ssh root@tu-vps-ip
```

### 2. Descargar archivos
```bash
# Crear directorio
mkdir -p /opt/sports-event-manager
cd /opt/sports-event-manager

# Copiar todos los archivos del proyecto aquí
# Usa SCP, SFTP, o cualquier método para subir:
# - Todos los archivos .py
# - requirements.txt
# - install.sh
# - carpeta static/ con index.html
```

### 3. Ejecutar instalador
```bash
chmod +x install.sh
./install.sh
```

El instalador te pedirá:
- URL del panel XUI (ej: `https://89.117.75.43/rnVKrSLe/`)
- API Key (ej: `745A05F3D735ECBAA4B796A37D83376B`)

¡Eso es todo! El script:
- ✅ Instala dependencias
- ✅ Configura el entorno
- ✅ Prueba la conexión
- ✅ Crea los servicios
- ✅ Configura Nginx
- ✅ Inicia todo automáticamente

### 4. Acceder al dashboard
```
http://tu-vps-ip
```

---

## Agregar tu Primer Evento

### Opción A: Desde CLI (Más fácil)
```bash
cd /opt/sports-event-manager
source venv/bin/activate
python3 add_event.py
```
Sigue las instrucciones en pantalla.

### Opción B: Via API
```bash
curl -X POST http://localhost:5000/api/events \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Mi Primer Evento",
    "sport_type": "football",
    "league": "Liga",
    "team_home": "Equipo A",
    "team_away": "Equipo B",
    "event_time": "2026-01-16T20:00:00",
    "stream_url": "http://tu-stream-url.m3u8",
    "quality": "HD"
  }'
```

### Opción C: Desde el Dashboard (Próximamente)
El dashboard tendrá un botón "Agregar Evento" para hacerlo visualmente.

---

## Flujo de Trabajo Típico

1. **Agregar eventos** (por CLI o API)
   ```bash
   python3 add_event.py
   ```

2. **Revisar en dashboard**
   - Abre: `http://tu-vps-ip`
   - Ve a "Pendientes"

3. **Aprobar eventos**
   - Click en "✓ Aprobar"
   - Se crea el stream automáticamente en XUI

4. **Dejar que el sistema trabaje**
   - El daemon inicia streams 15 min antes
   - Monitorea salud de streams
   - Detiene streams 3 horas después

5. **Gestión manual (opcional)**
   - Puedes iniciar/detener manualmente
   - Reintentar eventos fallidos
   - Denegar eventos no deseados

---

## Comandos Esenciales

### Ver logs en tiempo real
```bash
# API
journalctl -u sports-api.service -f

# Daemon
journalctl -u sports-daemon.service -f
```

### Reiniciar servicios
```bash
systemctl restart sports-api.service
systemctl restart sports-daemon.service
```

### Ver estado
```bash
systemctl status sports-*
```

### Agregar evento rápido
```bash
cd /opt/sports-event-manager
source venv/bin/activate
python3 add_event.py
```

---

## Solución Rápida de Problemas

### Dashboard no carga
```bash
systemctl status sports-api.service
systemctl restart sports-api.service
```

### Eventos no se inician automáticamente
```bash
systemctl status sports-daemon.service
systemctl restart sports-daemon.service
journalctl -u sports-daemon.service -f
```

### No conecta con XUI
```bash
cd /opt/sports-event-manager
source venv/bin/activate
python3 xui_validator.py
```

### Ver todos los eventos
```bash
curl http://localhost:5000/api/events | python3 -m json.tool
```

---

## Estructura de Carpetas

```
/opt/sports-event-manager/
├── *.py              # Scripts Python
├── events.json       # Base de datos de eventos
├── static/           # Dashboard web
│   └── index.html
├── venv/            # Entorno Python
└── *.log            # Archivos de log
```

---

## Ejemplos de Eventos

### Fútbol
```json
{
  "title": "Champions League - Real Madrid vs PSG",
  "sport_type": "football",
  "league": "UEFA Champions League",
  "team_home": "Real Madrid",
  "team_away": "PSG",
  "event_time": "2026-01-20T21:00:00",
  "stream_url": "http://stream.com/ucl.m3u8",
  "quality": "FHD"
}
```

### Basquetbol
```json
{
  "title": "NBA - Celtics vs Heat",
  "sport_type": "basketball",
  "league": "NBA",
  "team_home": "Celtics",
  "team_away": "Heat",
  "event_time": "2026-01-21T19:30:00",
  "stream_url": "http://stream.com/nba.m3u8",
  "quality": "HD"
}
```

### Boxing
```json
{
  "title": "Canelo vs Bivol",
  "sport_type": "boxing",
  "league": "Boxing",
  "team_home": "Canelo Álvarez",
  "team_away": "Dmitry Bivol",
  "event_time": "2026-01-25T22:00:00",
  "stream_url": "http://stream.com/boxing.m3u8",
  "quality": "FHD"
}
```

---

## URLs del Sistema

- **Dashboard**: `http://tu-vps-ip`
- **API Base**: `http://tu-vps-ip:5000/api`
- **Docs API**: Ver README.md completo

---

## Próximos Pasos

1. ✅ Sistema instalado y funcionando
2. 📝 Agregar eventos de prueba
3. 🎯 Probar aprobar/denegar desde dashboard
4. ⚡ Dejar que el sistema automatice
5. 📊 Monitorear logs y estadísticas

---

## Soporte

¿Problemas? Revisa:
1. Logs: `journalctl -u sports-* -f`
2. README.md completo
3. Estados: `systemctl status sports-*`

---

¡Listo! Tu sistema está corriendo 🚀

**Dashboard**: http://tu-vps-ip
