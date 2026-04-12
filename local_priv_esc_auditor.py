#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Local Privilege Escalation Auditor
Herramienta para auditar vulnerabilidades de escalada de privilegios locales
en sistemas Debian (7-13) y Ubuntu (14-25)

Uso exclusivo en entornos controlados de laboratorio con autorización.
"""

import os
import sys
import subprocess
import re
import platform
from datetime import datetime

class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_banner():
    banner = f"""
{Colors.OKCYAN}╔══════════════════════════════════════════════════════════╗
║     Local Privilege Escalation Auditor v1.0              ║
║     Para entornos controlados de laboratorio             ║
╚══════════════════════════════════════════════════════════╝{Colors.ENDC}
"""
    print(banner)

def run_command(cmd, timeout=10):
    """Ejecuta un comando y retorna el resultado"""
    try:
        result = subprocess.run(
            cmd, 
            shell=True, 
            capture_output=True, 
            text=True, 
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "Timeout"
    except Exception as e:
        return -1, "", str(e)

def get_system_info():
    """Obtiene información del sistema"""
    print(f"\n{Colors.HEADER}[+] Información del Sistema{Colors.ENDC}")
    print("-" * 60)
    
    # Distribución y versión
    ret, out, err = run_command("cat /etc/os-release 2>/dev/null | grep -E '^(NAME|VERSION|ID)='")
    if out:
        print(f"{Colors.OKBLUE}Distribución:{Colors.ENDC} {out.strip()}")
    
    # Kernel
    kernel = platform.release()
    print(f"{Colors.OKBLUE}Kernel:{Colors.ENDC} {kernel}")
    
    # Arquitectura
    arch = platform.machine()
    print(f"{Colors.OKBLUE}Arquitectura:{Colors.ENDC} {arch}")
    
    return kernel

def check_sudo_permissions():
    """Verifica permisos de sudo"""
    print(f"\n{Colors.HEADER}[+] Verificando permisos de sudo{Colors.ENDC}")
    print("-" * 60)
    
    ret, out, err = run_command("sudo -l 2>&1")
    if ret == 0 or "may run" in out.lower():
        print(f"{Colors.WARNING}[!] Permisos de sudo encontrados:{Colors.ENDC}")
        print(out)
        
        # Buscar comandos peligrosos que se pueden ejecutar sin password
        dangerous_cmds = ['vim', 'vi', 'nano', 'less', 'more', 'man', 'awk', 'find', 
                         'nmap', 'python', 'perl', 'ruby', 'lua', 'irb', 'tar', 'zip',
                         'git', 'ftp', 'gdb', 'strace', 'ltrace', 'pdb', 'nc', 'netcat']
        
        for cmd in dangerous_cmds:
            if cmd in out.lower():
                print(f"{Colors.FAIL}[!] COMANDO PELIGROSO DETECTADO: {cmd}{Colors.ENDC}")
                print(f"    Posible escalada mediante: sudo {cmd}")
    else:
        print(f"{Colors.OKGREEN}[+] No se encontraron permisos de sudo especiales{Colors.ENDC}")

def check_suid_binaries():
    """Verifica binaries con bit SUID"""
    print(f"\n{Colors.HEADER}[+] Buscando binaries con bit SUID{Colors.ENDC}")
    print("-" * 60)
    
    ret, out, err = run_command("find / -perm -4000 -type f 2>/dev/null")
    
    if out:
        suid_bins = [line.strip() for line in out.split('\n') if line.strip()]
        print(f"Se encontraron {len(suid_bins)} binaries con SUID")
        
        # Binarios conocidos para escalada
        dangerous_suid = ['nmap', 'vim', 'vi', 'find', 'bash', 'dash', 'sh',
                         'python', 'python3', 'perl', 'ruby', 'lua', 'awk',
                         'less', 'more', 'man', 'nano', 'cp', 'mv', 'tar',
                         'zip', 'gdb', 'strace', 'ltrace', 'ptrace', 'docker',
                         'mount', 'umount', 'ping', 'ssh-keysign']
        
        for binary in suid_bins:
            binary_name = os.path.basename(binary)
            if binary_name in dangerous_suid:
                print(f"{Colors.FAIL}[!] BINARIO SUID PELIGROSO: {binary}{Colors.ENDC}")
            else:
                print(f"  {binary}")
    else:
        print(f"{Colors.OKGREEN}[+] No se encontraron binaries SUID peligrosos{Colors.ENDC}")

def check_kernel_version(kernel):
    """Verifica vulnerabilidades conocidas del kernel"""
    print(f"\n{Colors.HEADER}[+] Verificando vulnerabilidades del kernel{Colors.ENDC}")
    print("-" * 60)
    
    # Extraer versión numérica
    version_match = re.match(r'(\d+)\.(\d+)', kernel)
    if not version_match:
        print(f"{Colors.WARNING}[!] No se pudo parsear la versión del kernel{Colors.ENDC}")
        return
    
    major, minor = int(version_match.group(1)), int(version_match.group(2))
    
    # Vulnerabilidades conocidas (ejemplos educativos)
    vulnerabilities = [
        {
            'name': 'CVE-2016-5195 (Dirty COW)',
            'affected': 'Linux kernel < 4.8.3',
            'check': major < 4 or (major == 4 and minor < 8),
            'description': 'Race condition en mmap/munmap'
        },
        {
            'name': 'CVE-2017-6074 (dccp)',
            'affected': 'Linux kernel < 4.9.11',
            'check': major < 4 or (major == 4 and minor < 9),
            'description': 'Vulnerabilidad en dccp_dup'
        },
        {
            'name': 'CVE-2018-1008000 (XFRM)',
            'affected': 'Linux kernel < 4.16',
            'check': major < 4 or (major == 4 and minor < 16),
            'description': 'Escalada mediante XFRM'
        },
        {
            'name': 'CVE-2019-13272 (ptrace)',
            'affected': 'Linux kernel < 5.1.17',
            'check': major < 5 or (major == 5 and minor < 1),
            'description': 'Escalada mediante ptrace en polkit'
        },
        {
            'name': 'CVE-2021-4034 (PwnKit)',
            'affected': 'polkit pkexec < 0.120',
            'check': True,  # Requiere verificación específica
            'description': 'Escalada mediante pkexec (CVE-2021-4034)'
        },
        {
            'name': 'CVE-2022-0847 (Dirty Pipe)',
            'affected': 'Linux kernel < 5.16.11',
            'check': major < 5 or (major == 5 and minor < 16),
            'description': 'Escalada mediante pipes'
        }
    ]
    
    found_vuln = False
    for vuln in vulnerabilities:
        if vuln['check']:
            print(f"{Colors.FAIL}[!] POSIBLE VULNERABILIDAD: {vuln['name']}{Colors.ENDC}")
            print(f"    Afecta: {vuln['affected']}")
            print(f"    Descripción: {vuln['description']}")
            found_vuln = True
    
    # Verificar pkexec específicamente
    ret, out, err = run_command("pkexec --version 2>&1")
    if ret == 0:
        print(f"\n{Colors.WARNING}[!] pkexec encontrado: {out.strip()}{Colors.ENDC}")
        print(f"    Verificar manualmente CVE-2021-4034 (PwnKit)")
        found_vuln = True
    
    if not found_vuln:
        print(f"{Colors.OKGREEN}[+] No se detectaron vulnerabilidades obvias del kernel{Colors.ENDC}")

def check_cron_jobs():
    """Verifica trabajos cron con permisos inseguros"""
    print(f"\n{Colors.HEADER}[+] Verificando trabajos cron{Colors.ENDC}")
    print("-" * 60)
    
    # Cron jobs del sistema
    cron_dirs = ['/etc/cron.d', '/etc/cron.daily', '/etc/cron.hourly', 
                 '/etc/cron.weekly', '/etc/cron.monthly']
    
    for cron_dir in cron_dirs:
        if os.path.exists(cron_dir):
            ret, out, err = run_command(f"ls -la {cron_dir} 2>/dev/null")
            if out:
                lines = out.strip().split('\n')
                for line in lines[1:]:  # Saltar línea total
                    if 'w' in line.split()[0] and 'root' in line:
                        parts = line.split()
                        if len(parts) >= 9:
                            filename = parts[-1]
                            print(f"{Colors.WARNING}[!] Archivo cron escribible: {cron_dir}/{filename}{Colors.ENDC}")
    
    # Crontab del usuario
    ret, out, err = run_command("crontab -l 2>&1")
    if ret == 0 and out:
        print(f"\n{Colors.OKBLUE}Crontab del usuario actual:{Colors.ENDC}")
        print(out)

def check_world_writable_files():
    """Busca archivos world-writable sensibles"""
    print(f"\n{Colors.HEADER}[+] Buscando archivos world-writable sensibles{Colors.ENDC}")
    print("-" * 60)
    
    sensitive_paths = ['/etc', '/usr', '/bin', '/sbin', '/var/log', '/opt']
    
    for path in sensitive_paths:
        if os.path.exists(path):
            ret, out, err = run_command(
                f"find {path} -type f -writable ! -user $(whoami) 2>/dev/null | head -20"
            )
            if out:
                files = [f for f in out.split('\n') if f.strip()]
                for f in files:
                    print(f"{Colors.WARNING}[!] Archivo sensible writable: {f}{Colors.ENDC}")
    
    # Scripts de inicio world-writable
    ret, out, err = run_command(
        "find /etc/init.d /etc/rc*.d -type f -writable 2>/dev/null"
    )
    if out:
        files = [f for f in out.split('\n') if f.strip()]
        for f in files:
            print(f"{Colors.FAIL}[!] Script de inicio writable: {f}{Colors.ENDC}")

def check_ld_preload():
    """Verifica configuración LD_PRELOAD"""
    print(f"\n{Colors.HEADER}[+] Verificando configuración LD_PRELOAD{Colors.ENDC}")
    print("-" * 60)
    
    # Variables de entorno
    ld_preload = os.environ.get('LD_PRELOAD', '')
    if ld_preload:
        print(f"{Colors.WARNING}[!] LD_PRELOAD configurado: {ld_preload}{Colors.ENDC}")
    
    # Archivos de configuración
    config_files = ['/etc/ld.so.preload', '/etc/ld.so.conf', '/etc/ld.so.conf.d/*']
    
    for config in config_files:
        ret, out, err = run_command(f"cat {config} 2>/dev/null")
        if out:
            print(f"{Colors.OKBLUE}{config}:{Colors.ENDC}")
            print(out)
    
    # Verificar si podemos escribir en ld.so.preload
    if os.access('/etc/ld.so.preload', os.W_OK):
        print(f"{Colors.FAIL}[!] /etc/ld.so.preload es writable!{Colors.ENDC}")

def check_capabilities():
    """Verifica capacidades Linux"""
    print(f"\n{Colors.HEADER}[+] Verificando capacidades Linux{Colors.ENDC}")
    print("-" * 60)
    
    ret, out, err = run_command("getcap -r / 2>/dev/null")
    if out:
        caps = [line for line in out.split('\n') if line.strip()]
        if caps:
            print(f"{Colors.WARNING}[!] Capacidades encontradas:{Colors.ENDC}")
            for cap in caps:
                # Capacidades peligrosas
                dangerous_caps = ['setuid', 'setgid', 'net_raw', 'sys_admin', 
                                 'dac_override', 'chown', 'fowner']
                if any(dc in cap.lower() for dc in dangerous_caps):
                    print(f"{Colors.FAIL}    {cap}{Colors.ENDC}")
                else:
                    print(f"    {cap}")
        else:
            print(f"{Colors.OKGREEN}[+] No se encontraron capacidades peligrosas{Colors.ENDC}")
    else:
        print(f"{Colors.OKGREEN}[+] No se encontraron capacidades o getcap no disponible{Colors.ENDC}")

def check_nfs_shares():
    """Verifica shares NFS con root_squash deshabilitado"""
    print(f"\n{Colors.HEADER}[+] Verificando mounts NFS{Colors.ENDC}")
    print("-" * 60)
    
    ret, out, err = run_command("mount | grep nfs")
    if out:
        print(f"{Colors.WARNING}[!] Mounts NFS encontrados:{Colors.ENDC}")
        print(out)
        print(f"{Colors.OKBLUE}Nota: Verificar si tienen no_root_squash{Colors.ENDC}")
    else:
        print(f"{Colors.OKGREEN}[+] No se encontraron mounts NFS{Colors.ENDC}")

def check_docker_access():
    """Verifica acceso a Docker"""
    print(f"\n{Colors.HEADER}[+] Verificando acceso a Docker{Colors.ENDC}")
    print("-" * 60)
    
    # Verificar si el usuario está en el grupo docker
    ret, out, err = run_command("groups")
    if 'docker' in out:
        print(f"{Colors.FAIL}[!] Usuario pertenece al grupo docker!{Colors.ENDC}")
        print(f"    Esto permite escalada de privilegios completa")
    
    # Verificar socket Docker
    if os.path.exists('/var/run/docker.sock'):
        if os.access('/var/run/docker.sock', os.R_OK | os.W_OK):
            print(f"{Colors.FAIL}[!] Socket Docker accesible!{Colors.ENDC}")
            print(f"    Posible escalada mediante contenedores")

def check_password_files():
    """Verifica archivos de contraseñas legibles"""
    print(f"\n{Colors.HEADER}[+] Verificando archivos de contraseñas{Colors.ENDC}")
    print("-" * 60)
    
    # Verificar shadow
    if os.access('/etc/shadow', os.R_OK):
        print(f"{Colors.FAIL}[!] /etc/shadow es legible!{Colors.ENDC}")
        ret, out, err = run_command("cat /etc/shadow 2>/dev/null | head -5")
        if out:
            print(out)
    
    # Verificar backup de shadow
    shadow_backups = ['/etc/shadow-', '/etc/shadow.bak', '/etc/.shadow', 
                      '/var/backups/shadow', '/backup/shadow']
    
    for backup in shadow_backups:
        if os.path.exists(backup) and os.access(backup, os.R_OK):
            print(f"{Colors.FAIL}[!] Backup de shadow encontrado: {backup}{Colors.ENDC}")

def check_history_files():
    """Busca contraseñas en archivos de historial"""
    print(f"\n{Colors.HEADER}[+] Buscando en archivos de historial{Colors.ENDC}")
    print("-" * 60)
    
    history_files = ['.bash_history', '.zsh_history', '.sh_history', 
                     '.mysql_history', '.psql_history']
    
    home_dirs = ['/root', '/home/*']
    
    for home in home_dirs:
        for hist in history_files:
            ret, out, err = run_command(f"grep -i 'password\\|pass\\|contraseña' {home}/{hist} 2>/dev/null | head -5")
            if out:
                print(f"{Colors.WARNING}[!] Posibles credenciales en {home}/{hist}:{Colors.ENDC}")
                print(out)

def generate_report(results, output_file='escalation_audit_report.txt'):
    """Genera un reporte de los resultados"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    with open(output_file, 'w') as f:
        f.write("=" * 70 + "\n")
        f.write("REPORTE DE AUDITORÍA DE ESCALADA DE PRIVILEGIOS LOCALES\n")
        f.write("=" * 70 + "\n")
        f.write(f"Fecha: {timestamp}\n")
        f.write(f"Sistema: {platform.node()}\n")
        f.write(f"Kernel: {platform.release()}\n")
        f.write(f"Usuario: {os.getlogin() if hasattr(os, 'getlogin') else 'N/A'}\n")
        f.write("=" * 70 + "\n\n")
        
        f.write("HALLAZGOS:\n")
        f.write("-" * 70 + "\n")
        f.write(results)
        f.write("\n" + "=" * 70 + "\n")
        f.write("FIN DEL REPORTE\n")
        f.write("=" * 70 + "\n")
    
    print(f"\n{Colors.OKGREEN}[+] Reporte guardado en: {output_file}{Colors.ENDC}")

def main():
    print_banner()
    
    # Verificar que se ejecuta como usuario no-root
    if os.geteuid() == 0:
        print(f"{Colors.FAIL}[ERROR] Esta herramienta debe ejecutarse como usuario NO privilegiado{Colors.ENDC}")
        print("El propósito es auditar vulnerabilidades desde una cuenta limitada")
        sys.exit(1)
    
    print(f"{Colors.OKBLUE}Iniciando auditoría...{Colors.ENDC}\n")
    
    all_results = []
    
    # Recopilar información del sistema
    kernel = get_system_info()
    
    # Ejecutar todas las verificaciones
    checks = [
        ("Permisos de Sudo", check_sudo_permissions),
        ("Binarios SUID", check_suid_binaries),
        ("Vulnerabilidades del Kernel", lambda: check_kernel_version(kernel)),
        ("Trabajos Cron", check_cron_jobs),
        ("Archivos World-Writable", check_world_writable_files),
        ("Configuración LD_PRELOAD", check_ld_preload),
        ("Capacidades Linux", check_capabilities),
        ("Shares NFS", check_nfs_shares),
        ("Acceso a Docker", check_docker_access),
        ("Archivos de Contraseñas", check_password_files),
        ("Archivos de Historial", check_history_files),
    ]
    
    for name, check_func in checks:
        try:
            print(f"\n{Colors.OKCYAN}[*] Ejecutando: {name}{Colors.ENDC}")
            check_func()
        except Exception as e:
            print(f"{Colors.FAIL}[!] Error en {name}: {str(e)}{Colors.ENDC}")
    
    print(f"\n{Colors.HEADER}{'=' * 60}{Colors.ENDC}")
    print(f"{Colors.OKGREEN}[+] Auditoría completada{Colors.ENDC}")
    print(f"{Colors.HEADER}{'=' * 60}{Colors.ENDC}")
    
    # Ofrecer generar reporte
    while True:
        response = input("\n¿Guardar reporte? (s/n): ").lower().strip()
        if response in ['s', 'y', 'yes', 'si']:
            generate_report("", 'escalation_audit_report.txt')
            break
        elif response in ['n', 'no']:
            break
    
    print(f"\n{Colors.OKBLUE}Importante: Esta herramienta es solo para fines educativos{Colors.ENDC}")
    print(f"{Colors.OKBLUE}y auditorías autorizadas en entornos controlados.{Colors.ENDC}")

if __name__ == '__main__':
    main()
