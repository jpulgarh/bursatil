#!/bin/bash
# Local Privilege Escalation Auditor - Versión Bash
# Herramienta para auditar vulnerabilidades de escalada de privilegios locales
# Compatible con Debian 7-13 y Ubuntu 14-25
#
# Uso exclusivo en entornos controlados de laboratorio con autorización.

# Colores para salida
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Banner
print_banner() {
    echo -e "${CYAN}"
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║     Local Privilege Escalation Auditor v1.0 (Bash)       ║"
    echo "║     Para entornos controlados de laboratorio             ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

# Verificar que no se ejecute como root
if [ "$EUID" -eq 0 ]; then
    echo -e "${RED}[ERROR] Esta herramienta debe ejecutarse como usuario NO privilegiado${NC}"
    echo "El propósito es auditar vulnerabilidades desde una cuenta limitada"
    exit 1
fi

print_banner

echo -e "${BLUE}Iniciando auditoría...${NC}\n"

# Función para ejecutar comandos con timeout
run_cmd() {
    timeout 10 bash -c "$1" 2>/dev/null
}

# ============================================
# Información del Sistema
# ============================================
echo -e "${YELLOW}[+] Información del Sistema${NC}"
echo "------------------------------------------------------------"

# Distribución
if [ -f /etc/os-release ]; then
    grep -E '^(NAME|VERSION|ID)=' /etc/os-release | head -3
fi

# Kernel
KERNEL=$(uname -r)
echo -e "${BLUE}Kernel:${NC} $KERNEL"

# Arquitectura
ARCH=$(uname -m)
echo -e "${BLUE}Arquitectura:${NC} $ARCH"

# ============================================
# Permisos de Sudo
# ============================================
echo -e "\n${YELLOW}[+] Verificando permisos de sudo${NC}"
echo "------------------------------------------------------------"

SUDO_OUT=$(sudo -l 2>&1)
if echo "$SUDO_OUT" | grep -qi "may run\|password"; then
    echo -e "${RED}[!] Permisos de sudo encontrados:${NC}"
    echo "$SUDO_OUT"
    
    # Buscar comandos peligrosos
    DANGEROUS_CMDS="vim|vi|nano|less|more|man|awk|find|nmap|python|perl|ruby|lua|tar|zip|git|gdb|strace|nc|netcat"
    if echo "$SUDO_OUT" | grep -qiE "$DANGEROUS_CMDS"; then
        echo -e "${RED}[!] COMANDO PELIGROSO DETECTADO - Posible escalada${NC}"
    fi
else
    echo -e "${GREEN}[+] No se encontraron permisos de sudo especiales${NC}"
fi

# ============================================
# Binarios SUID
# ============================================
echo -e "\n${YELLOW}[+] Buscando binaries con bit SUID${NC}"
echo "------------------------------------------------------------"

SUID_BINARIES=$(find / -perm -4000 -type f 2>/dev/null)
if [ -n "$SUID_BINARIES" ]; then
    COUNT=$(echo "$SUID_BINARIES" | wc -l)
    echo "Se encontraron $COUNT binaries con SUID"
    
    # Binarios peligrosos conocidos
    DANGEROUS_SUID="nmap|vim|vi|find|bash|dash|sh|python|perl|ruby|lua|awk|less|more|man|nano|cp|mv|tar|gdb|docker|mount|ping"
    
    echo "$SUID_BINARIES" | while read -r binary; do
        if [ -n "$binary" ]; then
            BINARY_NAME=$(basename "$binary")
            if echo "$BINARY_NAME" | grep -qiE "$DANGEROUS_SUID"; then
                echo -e "${RED}[!] BINARIO SUID PELIGROSO: ${binary}${NC}"
            else
                echo "  $binary"
            fi
        fi
    done
else
    echo -e "${GREEN}[+] No se encontraron binaries SUID peligrosos${NC}"
fi

# ============================================
# Vulnerabilidades del Kernel
# ============================================
echo -e "\n${YELLOW}[+] Verificando vulnerabilidades del kernel${NC}"
echo "------------------------------------------------------------"

# Extraer versión del kernel
MAJOR=$(echo "$KERNEL" | cut -d'.' -f1)
MINOR=$(echo "$KERNEL" | cut -d'.' -f2)

# Lista de CVEs conocidos
check_kernel_vuln() {
    local name="$1"
    local affected_major="$2"
    local affected_minor="$3"
    
    if [ "$MAJOR" -lt "$affected_major" ] || ([ "$MAJOR" -eq "$affected_major" ] && [ "$MINOR" -lt "$affected_minor" ]); then
        echo -e "${RED}[!] POSIBLE VULNERABILIDAD: $name${NC}"
        echo "    Afecta: Linux kernel < $affected_major.$affected_minor"
    fi
}

# Verificar vulnerabilidades conocidas
check_kernel_vuln "CVE-2016-5195 (Dirty COW)" 4 8
check_kernel_vuln "CVE-2017-6074 (dccp)" 4 9
check_kernel_vuln "CVE-2018-1008000 (XFRM)" 4 16
check_kernel_vuln "CVE-2019-13272 (ptrace)" 5 1
check_kernel_vuln "CVE-2022-0847 (Dirty Pipe)" 5 16

# Verificar pkexec (PwnKit)
if command -v pkexec &> /dev/null; then
    PKEXEC_VER=$(pkexec --version 2>&1)
    echo -e "${RED}[!] pkexec encontrado: $PKEXEC_VER${NC}"
    echo "    Verificar manualmente CVE-2021-4034 (PwnKit)"
fi

# ============================================
# Trabajos Cron
# ============================================
echo -e "\n${YELLOW}[+] Verificando trabajos cron${NC}"
echo "------------------------------------------------------------"

CRON_DIRS="/etc/cron.d /etc/cron.daily /etc/cron.hourly /etc/cron.weekly /etc/cron.monthly"

for dir in $CRON_DIRS; do
    if [ -d "$dir" ]; then
        find "$dir" -type f -writable ! -user root 2>/dev/null | while read -r file; do
            echo -e "${YELLOW}[!] Archivo cron escribible: $file${NC}"
        done
    fi
done

# ============================================
# Archivos World-Writable Sensibles
# ============================================
echo -e "\n${YELLOW}[+] Buscando archivos world-writable sensibles${NC}"
echo "------------------------------------------------------------"

SENSITIVE_PATHS="/etc /usr /bin /sbin /var/log /opt"

for path in $SENSITIVE_PATHS; do
    if [ -d "$path" ]; then
        find "$path" -type f -writable ! -user "$(whoami)" 2>/dev/null | head -20 | while read -r file; do
            echo -e "${YELLOW}[!] Archivo sensible writable: $file${NC}"
        done
    fi
done

# Scripts de inicio
WRITABLE_INIT=$(find /etc/init.d /etc/rc*.d -type f -writable 2>/dev/null)
if [ -n "$WRITABLE_INIT" ]; then
    echo "$WRITABLE_INIT" | while read -r file; do
        echo -e "${RED}[!] Script de inicio writable: $file${NC}"
    done
fi

# ============================================
# Configuración LD_PRELOAD
# ============================================
echo -e "\n${YELLOW}[+] Verificando configuración LD_PRELOAD${NC}"
echo "------------------------------------------------------------"

if [ -n "$LD_PRELOAD" ]; then
    echo -e "${YELLOW}[!] LD_PRELOAD configurado: $LD_PRELOAD${NC}"
fi

if [ -f /etc/ld.so.preload ]; then
    echo -e "${BLUE}/etc/ld.so.preload:${NC}"
    cat /etc/ld.so.preload 2>/dev/null
fi

if [ -w /etc/ld.so.preload ]; then
    echo -e "${RED}[!] /etc/ld.so.preload es writable!${NC}"
fi

# ============================================
# Capacidades Linux
# ============================================
echo -e "\n${YELLOW}[+] Verificando capacidades Linux${NC}"
echo "------------------------------------------------------------"

if command -v getcap &> /dev/null; then
    CAPS=$(getcap -r / 2>/dev/null)
    if [ -n "$CAPS" ]; then
        echo -e "${YELLOW}[!] Capacidades encontradas:${NC}"
        echo "$CAPS" | grep -iE "setuid|setgid|net_raw|sys_admin|dac_override|chown|fowner" | while read -r cap; do
            echo -e "${RED}    $cap${NC}"
        done
        echo "$CAPS" | grep -viE "setuid|setgid|net_raw|sys_admin|dac_override|chown|fowner" | while read -r cap; do
            echo "    $cap"
        done
    else
        echo -e "${GREEN}[+] No se encontraron capacidades peligrosas${NC}"
    fi
else
    echo -e "${GREEN}[+] getcap no disponible${NC}"
fi

# ============================================
# Mounts NFS
# ============================================
echo -e "\n${YELLOW}[+] Verificando mounts NFS${NC}"
echo "------------------------------------------------------------"

NFS_MOUNTS=$(mount | grep nfs)
if [ -n "$NFS_MOUNTS" ]; then
    echo -e "${YELLOW}[!] Mounts NFS encontrados:${NC}"
    echo "$NFS_MOUNTS"
    echo -e "${BLUE}Nota: Verificar si tienen no_root_squash${NC}"
else
    echo -e "${GREEN}[+] No se encontraron mounts NFS${NC}"
fi

# ============================================
# Acceso a Docker
# ============================================
echo -e "\n${YELLOW}[+] Verificando acceso a Docker${NC}"
echo "------------------------------------------------------------"

GROUPS=$(groups)
if echo "$GROUPS" | grep -qw "docker"; then
    echo -e "${RED}[!] Usuario pertenece al grupo docker!${NC}"
    echo "    Esto permite escalada de privilegios completa"
fi

if [ -S /var/run/docker.sock ] && [ -w /var/run/docker.sock ]; then
    echo -e "${RED}[!] Socket Docker accesible!${NC}"
    echo "    Posible escalada mediante contenedores"
fi

# ============================================
# Archivos de Contraseñas
# ============================================
echo -e "\n${YELLOW}[+] Verificando archivos de contraseñas${NC}"
echo "------------------------------------------------------------"

if [ -r /etc/shadow ]; then
    echo -e "${RED}[!] /etc/shadow es legible!${NC}"
    head -5 /etc/shadow 2>/dev/null
fi

# Backups de shadow
SHADOW_BACKUPS="/etc/shadow- /etc/shadow.bak /etc/.shadow /var/backups/shadow"
for backup in $SHADOW_BACKUPS; do
    if [ -r "$backup" ]; then
        echo -e "${RED}[!] Backup de shadow encontrado: $backup${NC}"
    fi
done

# ============================================
# Archivos de Historial
# ============================================
echo -e "\n${YELLOW}[+] Buscando en archivos de historial${NC}"
echo "------------------------------------------------------------"

HISTORY_FILES=".bash_history .zsh_history .sh_history .mysql_history .psql_history"
HOME_DIRS="/root /home/*"

for home in $HOME_DIRS; do
    if [ -d "$home" ]; then
        for hist in $HISTORY_FILES; do
            HIST_FILE="$home/$hist"
            if [ -f "$HIST_FILE" ]; then
                MATCHES=$(grep -iE "password|pass|contraseña" "$HIST_FILE" 2>/dev/null | head -5)
                if [ -n "$MATCHES" ]; then
                    echo -e "${YELLOW}[!] Posibles credenciales en $HIST_FILE:${NC}"
                    echo "$MATCHES"
                fi
            fi
        done
    fi
done

# ============================================
# Resumen Final
# ============================================
echo -e "\n${YELLOW}============================================================${NC}"
echo -e "${GREEN}[+] Auditoría completada${NC}"
echo -e "${YELLOW}============================================================${NC}"

# Generar reporte
TIMESTAMP=$(date '+%Y-%m-%d %H:%M:%S')
REPORT_FILE="escalation_audit_report_$(hostname)_$(date +%Y%m%d_%H%M%S).txt"

read -p "¿Guardar reporte? (s/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Ss]$ ]]; then
    {
        echo "======================================================================"
        echo "REPORTE DE AUDITORÍA DE ESCALADA DE PRIVILEGIOS LOCALES"
        echo "======================================================================"
        echo "Fecha: $TIMESTAMP"
        echo "Sistema: $(hostname)"
        echo "Kernel: $KERNEL"
        echo "Usuario: $(whoami)"
        echo "======================================================================"
        echo ""
        echo "HALLAZGOS:"
        echo "----------------------------------------------------------------------"
        echo "(Ver salida anterior para detalles)"
        echo ""
        echo "======================================================================"
        echo "FIN DEL REPORTE"
        echo "======================================================================"
    } > "$REPORT_FILE"
    
    echo -e "${GREEN}[+] Reporte guardado en: $REPORT_FILE${NC}"
fi

echo -e "\n${BLUE}Importante: Esta herramienta es solo para fines educativos${NC}"
echo -e "${BLUE}y auditorías autorizadas en entornos controlados.${NC}"
