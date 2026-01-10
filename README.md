# Sports Event Manager - Sistema de Automatización de Eventos Deportivos

Sistema completo para gestión automatizada de streams de eventos deportivos en panel XUI.ONE.

## 🎯 Características

- ✅ Gestión completa de eventos deportivos
- ✅ Aprobación/Denegación de eventos desde dashboard web
- ✅ Inicio/Detención automática de streams según horarios
- ✅ Monitoreo de salud de streams en vivo
- ✅ Reintentos automáticos con URLs de respaldo
- ✅ Dashboard web moderno y responsivo
- ✅ API REST completa
- ✅ Daemon de automatización en segundo plano

## 📋 Requisitos

- Python 3.8+
- VPS/Servidor con Ubuntu/Debian
- Acceso al panel XUI.ONE con API habilitada
- Nginx (opcional, para producción)

## 🚀 Instalación

### 1. Preparar el VPS

```bash
# Conectar al VPS
ssh root@tu-vps-ip

# Actualizar sistema
apt update && apt upgrade -y

# Instalar Python y dependencias
apt install -y python3 python3-pip python3-venv git

# Crear directorio del proyecto
mkdir -p /opt/sports-event-manager
cd /opt/sports-event-manager
```

### 2. Subir archivos al VPS

Desde tu máquina local, sube todos los archivos:

```bash
# Opción 1: Usando SCP
scp -r *.py requirements.txt static/ root@tu-vps-ip:/opt/sports-event-manager/

# Opción 2: Usando Git
# (primero sube los archivos a un repositorio Git privado)
git clone tu-repo /opt/sports-event-manager
```

### 3. Configurar el entorno

```bash
cd /opt/sports-event-manager

# Crear entorno virtual
python3 -m venv venv

# Activar entorno
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### 4. Configurar credenciales

Edita los archivos para configurar tus credenciales:

```bash
nano api_server.py
# Busca y modifica:
# BASE_URL = "https://89.117.75.43/rnVKrSLe/"
# API_KEY = "745A05F3D735ECBAA4B796A37D83376B"

nano automation_daemon.py
# Busca y modifica las mismas credenciales
```

### 5. Probar conexión

```bash
# Activar entorno si no está activado
source venv/bin/activate

# Probar validador
python3 xui_validator.py
```

Si la validación es exitosa, verás:
```
✓ API CONNECTION VALIDATED!
STATUS: READY TO PROCEED ✓
```

## 🎮 Uso del Sistema

### Método 1: Ejecución Manual (Para pruebas)

#### Terminal 1: API Server
```bash
cd /opt/sports-event-manager
source venv/bin/activate
python3 api_server.py
```
El API estará disponible en: `http://tu-vps-ip:5000`

#### Terminal 2: Daemon de Automatización
```bash
cd /opt/sports-event-manager
source venv/bin/activate
python3 automation_daemon.py
```

### Método 2: Servicios Systemd (Producción)

#### Crear servicio para API

```bash
nano /etc/systemd/system/sports-api.service
```

Contenido:
```ini
[Unit]
Description=Sports Event Manager API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/sports-event-manager
Environment="PATH=/opt/sports-event-manager/venv/bin"
ExecStart=/opt/sports-event-manager/venv/bin/python3 /opt/sports-event-manager/api_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### Crear servicio para Daemon

```bash
nano /etc/systemd/system/sports-daemon.service
```

Contenido:
```ini
[Unit]
Description=Sports Event Automation Daemon
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/sports-event-manager
Environment="PATH=/opt/sports-event-manager/venv/bin"
ExecStart=/opt/sports-event-manager/venv/bin/python3 /opt/sports-event-manager/automation_daemon.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### Activar servicios

```bash
# Recargar systemd
systemctl daemon-reload

# Habilitar servicios
systemctl enable sports-api.service
systemctl enable sports-daemon.service

# Iniciar servicios
systemctl start sports-api.service
systemctl start sports-daemon.service

# Ver estado
systemctl status sports-api.service
systemctl status sports-daemon.service

# Ver logs
journalctl -u sports-api.service -f
journalctl -u sports-daemon.service -f
```

## 🌐 Acceder al Dashboard

### Desarrollo (Sin Nginx)
```
http://tu-vps-ip:5000
```

### Producción (Con Nginx) - Recomendado

#### Instalar Nginx
```bash
apt install -y nginx
```

#### Configurar Nginx
```bash
nano /etc/nginx/sites-available/sports-events
```

Contenido:
```nginx
server {
    listen 80;
    server_name tu-dominio.com;  # o usa la IP del VPS

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

#### Activar sitio
```bash
ln -s /etc/nginx/sites-available/sports-events /etc/nginx/sites-enabled/
nginx -t
systemctl restart nginx
```

Ahora accede en: `http://tu-vps-ip` o `http://tu-dominio.com`

## 📊 Uso del Dashboard

### Flujo de Trabajo

1. **Agregar Evento** (Por API o manualmente en JSON)
   - Los eventos se agregan con status `pending`

2. **Revisar Pendientes**
   - Abre el dashboard
   - Ve a la pestaña "Pendientes"
   - Revisa los eventos del día

3. **Aprobar/Denegar**
   - **Aprobar**: Crea el stream en el panel XUI automáticamente
   - **Denegar**: Marca el evento como denegado con razón

4. **Automatización**
   - El daemon inicia streams 15 minutos antes del evento
   - Detiene streams 3 horas después del inicio
   - Monitorea salud de streams cada 2 minutos

5. **Gestión Manual**
   - Puedes iniciar/detener streams manualmente desde el dashboard
   - Reintentar eventos fallidos con nueva URL

## 📝 Agregar Eventos

### Método 1: Via API

```bash
curl -X POST http://tu-vps-ip:5000/api/events \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Copa Libertadores - Final",
    "sport_type": "football",
    "league": "CONMEBOL Libertadores",
    "team_home": "River Plate",
    "team_away": "Boca Juniors",
    "event_time": "2026-01-15T20:00:00",
    "stream_url": "http://streaming.example.com/stream.m3u8",
    "backup_urls": ["http://backup.example.com/stream.m3u8"],
    "quality": "FHD",
    "language": "es"
  }'
```

### Método 2: Script Python

```python
import requests

event = {
    "title": "NBA - Lakers vs Warriors",
    "sport_type": "basketball",
    "league": "NBA",
    "team_home": "Lakers",
    "team_away": "Warriors",
    "event_time": "2026-01-15T19:30:00",
    "stream_url": "http://stream.example.com/nba.m3u8",
    "quality": "HD"
}

response = requests.post(
    "http://tu-vps-ip:5000/api/events",
    json=event
)

print(response.json())
```

### Método 3: Editar JSON directamente

```bash
nano /opt/sports-event-manager/events.json
```

## 🔍 Endpoints de la API

### Eventos
- `GET /api/events` - Listar todos los eventos
- `GET /api/events/pending` - Eventos pendientes
- `GET /api/events/live` - Eventos en vivo
- `GET /api/events/upcoming` - Eventos próximos
- `GET /api/events/<id>` - Obtener evento específico
- `POST /api/events` - Crear nuevo evento
- `POST /api/events/<id>/approve` - Aprobar evento
- `POST /api/events/<id>/deny` - Denegar evento
- `POST /api/events/<id>/retry` - Reintentar evento
- `POST /api/events/<id>/start` - Iniciar stream
- `POST /api/events/<id>/stop` - Detener stream

### Monitoreo
- `GET /api/monitor/live` - Monitorear todos los streams vivos
- `GET /api/monitor/stream/<id>` - Monitorear stream específico

### Estadísticas
- `GET /api/stats/summary` - Resumen de estadísticas

### Sistema
- `GET /api/system/health` - Estado del sistema
- `GET /api/sports` - Tipos de deportes disponibles

## 📂 Estructura de Archivos

```
/opt/sports-event-manager/
├── xui_client.py           # Cliente API para XUI.ONE
├── sports_events.py        # Gestión de eventos deportivos
├── automation_daemon.py    # Daemon de automatización
├── api_server.py          # API REST para dashboard
├── xui_validator.py       # Validador de conexión
├── requirements.txt       # Dependencias Python
├── events.json           # Base de datos de eventos
├── static/
│   └── index.html        # Dashboard web
└── venv/                 # Entorno virtual Python
```

## 🐛 Solución de Problemas

### El API no conecta con XUI
```bash
# Verificar credenciales
python3 xui_validator.py

# Ver logs del servicio
journalctl -u sports-api.service -f
```

### El daemon no inicia streams
```bash
# Ver logs
journalctl -u sports-daemon.service -f

# Verificar que el evento esté aprobado
curl http://localhost:5000/api/events/pending
```

### Dashboard no carga
```bash
# Verificar que el API esté corriendo
systemctl status sports-api.service

# Verificar puerto
netstat -tulpn | grep 5000

# Ver logs de Nginx
tail -f /var/log/nginx/error.log
```

## 🔐 Seguridad

### Recomendaciones:

1. **Firewall**
```bash
ufw allow 22    # SSH
ufw allow 80    # HTTP
ufw allow 443   # HTTPS (si usas SSL)
ufw enable
```

2. **Autenticación** (Próxima versión)
   - Agregar sistema de login
   - Tokens JWT para API

3. **SSL/HTTPS**
   - Usar Let's Encrypt con Nginx
   - Cerrar puerto 5000 externamente

## 📈 Monitoreo

### Comandos útiles:

```bash
# Ver logs en tiempo real
tail -f automation_daemon.log

# Ver estado de servicios
systemctl status sports-*

# Ver conexiones activas
ss -tulpn | grep 5000

# Ver uso de recursos
htop
```

## 🔄 Actualizaciones

```bash
cd /opt/sports-event-manager

# Detener servicios
systemctl stop sports-api.service
systemctl stop sports-daemon.service

# Actualizar código (si usas Git)
git pull

# O actualizar archivos manualmente
# scp nuevos_archivos...

# Reiniciar servicios
systemctl start sports-api.service
systemctl start sports-daemon.service
```

## 📞 Soporte

Para problemas o dudas:
- Revisa los logs: `journalctl -u sports-api.service -f`
- Verifica la conexión: `python3 xui_validator.py`
- Asegúrate que las credenciales sean correctas

## 🎉 ¡Listo!

Tu sistema de automatización de eventos deportivos está configurado y listo para usar.

**Dashboard**: http://tu-vps-ip
**API**: http://tu-vps-ip:5000/api

¡Disfruta gestionando tus eventos deportivos de forma automatizada! ⚽🏀🎾
