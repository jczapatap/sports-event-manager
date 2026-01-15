#!/bin/bash

# M3U8 Import System Installer
# Sets up automatic daily import from M3U8 playlist

set -e

echo "============================================================"
echo "M3U8 IMPORT SYSTEM - INSTALADOR"
echo "============================================================"
echo ""

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

print_success() { echo -e "${GREEN}✓${NC} $1"; }
print_error() { echo -e "${RED}✗${NC} $1"; }
print_info() { echo -e "${YELLOW}→${NC} $1"; }

if [ "$EUID" -ne 0 ]; then 
    print_error "Este script debe ejecutarse como root"
    exit 1
fi

INSTALL_DIR="/opt/sports-event-manager"
cd $INSTALL_DIR

echo "Este sistema importará eventos automáticamente desde:"
echo "  URL: http://192.151.145.66/RokuTV/roku.php?list=live"
echo ""
echo "Características:"
echo "  • Importación automática diaria"
echo "  • Detección de duplicados"
echo "  • Parsing inteligente de equipos y horarios"
echo "  • Importación manual via API"
echo ""

# Step 1: Verify files
print_info "Verificando archivos..."
if [ ! -f "m3u8_importer.py" ]; then
    print_error "Falta m3u8_importer.py"
    exit 1
fi
if [ ! -f "daily_import_service.py" ]; then
    print_error "Falta daily_import_service.py"
    exit 1
fi
print_success "Archivos encontrados"

# Step 2: Set permissions
print_info "Configurando permisos..."
chmod +x m3u8_importer.py
chmod +x daily_import_service.py
print_success "Permisos configurados"

# Step 3: Test import manually
print_info "Probando importación manual..."
read -p "¿Deseas hacer una prueba de importación ahora? (s/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Ss]$ ]]; then
    source venv/bin/activate
    python3 m3u8_importer.py "http://192.151.145.66/RokuTV/roku.php?list=live"
    print_success "Prueba completada. Revisa los resultados arriba."
    read -p "Presiona Enter para continuar..."
fi

# Step 4: Ask for schedule time
print_info "Configurando horario de importación..."
read -p "¿A qué hora deseas ejecutar la importación diaria? (HH:MM, Enter para 06:00): " IMPORT_TIME
IMPORT_TIME=${IMPORT_TIME:-06:00}
print_success "Horario configurado: $IMPORT_TIME"

# Step 5: Ask for auto-approve
read -p "¿Aprobar automáticamente eventos importados? (s/n, Enter para 'n'): " -n 1 -r
echo
AUTO_APPROVE_FLAG=""
if [[ $REPLY =~ ^[Ss]$ ]]; then
    AUTO_APPROVE_FLAG="--auto-approve"
    print_success "Auto-aprobación: ACTIVADA"
else
    print_success "Auto-aprobación: DESACTIVADA (revisar manualmente)"
fi

# Step 6: Create systemd service
print_info "Creando servicio systemd..."

cat > /etc/systemd/system/m3u8-import.service << EOF
[Unit]
Description=M3U8 Daily Event Import Service
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python3 $INSTALL_DIR/daily_import_service.py --time $IMPORT_TIME $AUTO_APPROVE_FLAG
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

print_success "Servicio creado"

# Step 7: Enable and start service
print_info "Habilitando servicio..."
systemctl daemon-reload
systemctl enable m3u8-import.service
systemctl start m3u8-import.service
sleep 3
print_success "Servicio iniciado"

# Step 8: Verify
print_info "Verificando estado..."
SERVICE_STATUS=$(systemctl is-active m3u8-import.service)

if [ "$SERVICE_STATUS" = "active" ]; then
    print_success "M3U8 Import Service: Activo"
else
    print_error "M3U8 Import Service: $SERVICE_STATUS"
    journalctl -u m3u8-import.service -n 20 --no-pager
fi

echo ""
echo "============================================================"
print_success "INSTALACIÓN COMPLETADA"
echo "============================================================"
echo ""
echo "Configuración:"
echo "  URL de importación: http://192.151.145.66/RokuTV/roku.php?list=live"
echo "  Horario diario:     $IMPORT_TIME"
echo "  Auto-aprobar:       $([ -n "$AUTO_APPROVE_FLAG" ] && echo "SÍ" || echo "NO")"
echo ""
echo "Comandos útiles:"
echo "  Ver logs:           journalctl -u m3u8-import.service -f"
echo "  Estado:             systemctl status m3u8-import.service"
echo "  Reiniciar:          systemctl restart m3u8-import.service"
echo "  Importar ahora:     python3 m3u8_importer.py <URL>"
echo ""
echo "Importación manual via API:"
echo "  curl -X POST http://localhost:5000/api/import/m3u8 \\"
echo "    -H 'Content-Type: application/json' \\"
echo "    -d '{\"url\": \"<M3U8_URL>\", \"auto_approve\": false}'"
echo ""
print_success "¡El sistema importará eventos automáticamente!"
echo ""
