# Política de acceso remoto y VPN

**Código:** SEG-POL-003 · **Versión:** 4.2 · **Área:** Seguridad de la Información · **Vigente desde:** 2026-01-20

## 1. Alcance

1.1 Esta política regula todo acceso a recursos de Grupo Bahía desde fuera de las oficinas corporativas.

1.2 Incluye acceso por VPN, escritorio remoto, consolas cloud y aplicaciones expuestas a internet.

1.3 Los proveedores que requieran acceso remoto firman una addenda de seguridad y usan cuentas nominales de duración limitada.

## 2. VPN corporativa

2.1 La VPN es obligatoria para acceder a sistemas internos. El split tunneling está deshabilitado en los perfiles de producción.

2.2 El cliente VPN solo se instala en equipos gestionados por la empresa y con disco cifrado. No se admite VPN desde equipos personales.

2.3 Las sesiones VPN caducan a las 12 horas y requieren reautenticación con MFA.

2.4 El acceso a la red de administración requiere además una segunda aprobación y se concede por ventanas de 4 horas.

## 3. Escritorio remoto y bastiones

3.1 El acceso administrativo a servidores se realiza exclusivamente a través de bastiones con grabación de sesión.

3.2 Los bastiones aceptan conexiones solo desde la VPN y desde direcciones de la red corporativa; el resto se bloquea por defecto.

3.3 Las credenciales de los bastiones se emiten por sesión y caducan al cerrar la conexión.

3.4 Está prohibido copiar bases de datos de producción al portátil. Las extracciones se hacen a entornos de análisis aprobados.

## 4. Dispositivos y redes

4.1 Los equipos deben tener el agente de gestión activo, cifrado de disco, protección de pantalla y actualizaciones al día.

4.2 En redes públicas se prohíbe el acceso a sistemas internos salvo con VPN y red de confianza verificada.

4.3 Los routers domésticos deben usar WPA2 o WPA3 y contraseña distinta a la de fábrica. Seguridad puede solicitar una revisión en caso de incidente.

4.4 El uso de proxies personales, redes Tor o servicios de anonimización para acceder a sistemas corporativos está prohibido.

## 5. Terceros y soporte

5.1 Los proveedores acceden con cuentas propias, MFA y un plazo máximo de 30 días, prorrogable con justificación.

5.2 El acceso de soporte con visualización de pantalla requiere consentimiento del usuario y queda registrado en el ticket.

5.3 Las sesiones de soporte remoto no pueden iniciarse sin que la persona acepte explícitamente en el equipo.

## 6. Monitorización y excepciones

6.1 Seguridad registra conexiones VPN, accesos a bastiones y fallos de autenticación. Los registros se conservan 12 meses.

6.2 Las alertas por conexión desde países no habituales se revisan en el plazo de 1 hora durante horario laboral.

6.3 Las excepciones a esta política las aprueba el responsable de Seguridad y caducan en 90 días.

6.4 La pérdida o robo de un dispositivo se reporta de inmediato para revocar certificados y sesiones.
