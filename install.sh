#!/bin/bash

# Sports Event Manager - Installation Script
# This script automates the installation process

set -e

echo "============================================================"
echo "SPORTS EVENT MANAGER - INSTALACIÓN AUTOMÁTICA"
echo "============================================================"
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${YELLOW}→${NC} $1"
}

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    print_error "Este script debe ejecutarse como root"
    echo "Usa: sudo $0"
    exit 1
fi

# Get installation directory
INSTALL_DIR="/opt/sports-event-manager"
echo "Directorio de instalación: $INSTALL_DIR"
echo ""

# Step 1: Install system dependencies
print_info "Instalando dependencias del sistema..."
apt update -qq
apt install -y python3 python3-pip python3-venv nginx > /dev/null 2>&1
print_success "Dependencias instaladas"

# Step 2: Create directory
print_info "Creando directorio de instalación..."
mkdir -p $INSTALL_DIR
cd $INSTALL_DIR
print_success "Directorio creado: $INSTALL_DIR"

# Step 3: Check if files exist
if [ ! -f "requirements.txt" ]; then
    print_error "Archivos del proyecto no encontrados en el directorio actual"
    print_info "Por favor, copia todos los archivos .py, requirements.txt y la carpeta static/"
    print_info "al directorio: $INSTALL_DIR"
    exit 1
fi

# Step 4: Create virtual environment
print_info "Creando entorno virtual Python..."
python3 -m venv venv
print_success "Entorno virtual creado"

# Step 5: Install Python dependencies
print_info "Instalando dependencias Python..."
source venv/bin/activate
pip install --quiet -r requirements.txt
print_success "Dependencias Python instaladas"

# Step 6: Get API credentials
echo ""
echo "============================================================"
echo "CONFIGURACIÓN DE CREDENCIALES"
echo "============================================================"
echo ""
read -p "URL Base del panel XUI (ej: https://89.117.75.43/rnVKrSLe/): " BASE_URL
read -p "API Key: " API_KEY

# Update credentials in files
print_info "Actualizando credenciales en archivos..."
sed -i "s|BASE_URL = \".*\"|BASE_URL = \"$BASE_URL\"|g" api_server.py
sed -i "s|API_KEY = \".*\"|API_KEY = \"$API_KEY\"|g" api_server.py
sed -i "s|self.base_url = \".*\"|self.base_url = \"$BASE_URL\"|g" xui_validator.py
sed -i "s|self.api_key = \".*\"|self.api_key = \"$API_KEY\"|g" xui_validator.py
sed -i "s|BASE_URL = \".*\"|BASE_URL = \"$BASE_URL\"|g" automation_daemon.py
sed -i "s|API_KEY = \".*\"|API_KEY = \"$API_KEY\"|g" automation_daemon.py
print_success "Credenciales actualizadas"

# Step 7: Test connection
print_info "Probando conexión con el panel XUI..."
if python3 xui_validator.py 2>&1 | grep -q "READY TO PROCEED"; then
    print_success "Conexión exitosa con el panel XUI"
else
    print_error "No se pudo conectar con el panel XUI"
    print_info "Verifica las credenciales y la conectividad de red"
    exit 1
fi

# Step 8: Create systemd services
print_info "Creando servicios systemd..."

# API Service
cat > /etc/systemd/system/sports-api.service << EOF
[Unit]
Description=Sports Event Manager API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python3 $INSTALL_DIR/api_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Daemon Service
cat > /etc/systemd/system/sports-daemon.service << EOF
[Unit]
Description=Sports Event Automation Daemon
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python3 $INSTALL_DIR/automation_daemon.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

print_success "Servicios systemd creados"

# Step 9: Configure Nginx
print_info "Configurando Nginx..."

SERVER_IP=$(hostname -I | awk '{print $1}')

cat > /etc/nginx/sites-available/sports-events << EOF
server {
    listen 80;
    server_name $SERVER_IP;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
    }
}
EOF

ln -sf /etc/nginx/sites-available/sports-events /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default
nginx -t > /dev/null 2>&1
systemctl restart nginx
print_success "Nginx configurado"

# Step 10: Enable and start services
print_info "Habilitando y iniciando servicios..."
systemctl daemon-reload
systemctl enable sports-api.service > /dev/null 2>&1
systemctl enable sports-daemon.service > /dev/null 2>&1
systemctl start sports-api.service
systemctl start sports-daemon.service
sleep 3
print_success "Servicios iniciados"

# Step 11: Configure firewall (optional)
read -p "¿Configurar firewall UFW? (s/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Ss]$ ]]; then
    print_info "Configurando firewall..."
    ufw --force enable > /dev/null 2>&1
    ufw allow 22/tcp > /dev/null 2>&1
    ufw allow 80/tcp > /dev/null 2>&1
    ufw allow 443/tcp > /dev/null 2>&1
    print_success "Firewall configurado"
fi

# Step 12: Verify installation
print_info "Verificando instalación..."
sleep 2

API_STATUS=$(systemctl is-active sports-api.service)
DAEMON_STATUS=$(systemctl is-active sports-daemon.service)

echo ""
echo "============================================================"
echo "ESTADO DE SERVICIOS"
echo "============================================================"

if [ "$API_STATUS" = "active" ]; then
    print_success "API Service: Activo"
else
    print_error "API Service: Inactivo"
fi

if [ "$DAEMON_STATUS" = "active" ]; then
    print_success "Daemon Service: Activo"
else
    print_error "Daemon Service: Inactivo"
fi

echo ""
echo "============================================================"
echo "INSTALACIÓN COMPLETADA"
echo "============================================================"
echo ""
print_success "El sistema está instalado y funcionando"
echo ""
echo "Accede al dashboard en:"
echo "  → http://$SERVER_IP"
echo ""
echo "Comandos útiles:"
echo "  Ver logs API:     journalctl -u sports-api.service -f"
echo "  Ver logs Daemon:  journalctl -u sports-daemon.service -f"
echo "  Reiniciar API:    systemctl restart sports-api.service"
echo "  Reiniciar Daemon: systemctl restart sports-daemon.service"
echo "  Estado:           systemctl status sports-*"
echo ""
echo "Para agregar eventos:"
echo "  cd $INSTALL_DIR"
echo "  source venv/bin/activate"
echo "  python3 add_event.py"
echo ""
print_success "¡Disfruta tu sistema de gestión de eventos deportivos!"
echo ""
