# Política de contraseñas y autenticación multifactor

**Código:** SEG-POL-001 · **Versión:** 5.1 · **Área:** Seguridad de la Información · **Vigente desde:** 2026-04-01

## 1. Objeto y alcance

1.1 Esta política define los requisitos de credenciales y autenticación para todos los sistemas de Grupo Bahía, tanto internos como en la nube.

1.2 Aplica a empleados, contratistas, proveedores con acceso técnico y cuentas de servicio.

1.3 La unidad de Seguridad de la Información es la propietaria de la política y de las excepciones.

## 2. Requisitos de contraseñas

2.1 La longitud mínima es de 14 caracteres para cuentas humanas y 32 caracteres aleatorios para cuentas de servicio.

2.2 No se exige cambiar la contraseña periódicamente. Se cambia cuando hay evidencia de compromiso o a petición del usuario.

2.3 Las contraseñas se comprueban contra listas de contraseñas filtradas en el momento del cambio. Si aparecen en la lista, se rechazan.

2.4 Se prohíbe reutilizar la contraseña corporativa en servicios personales y compartirla por correo, chat o mensajería.

2.5 Los gestores de contraseñas corporativos están aprobados y son obligatorios para el personal técnico.

## 3. Autenticación multifactor

3.1 MFA es obligatorio para el correo, la VPN, el repositorio de código, el ERP y cualquier consola de administración cloud.

3.2 Se prefieren llaves físicas FIDO2 o passkeys. Las aplicaciones de códigos temporales se aceptan como segundo factor cuando no hay llave.

3.3 El SMS solo se admite como factor de respaldo temporal, con aprobación de Seguridad y por un máximo de 30 días.

3.4 El personal con privilegios de administrador usa llave física obligatoria y no puede desactivar MFA por sí mismo.

## 4. Cuentas privilegiadas

4.1 Las cuentas de administrador son nominativas y separadas de la cuenta de uso diario.

4.2 El acceso privilegiado se concede por un máximo de 90 días y se revisa al final del periodo. Las cuentas permanentes requieren justificación escrita.

4.3 Las acciones administrativas en producción se registran en una sesión auditada con grabación de comandos.

4.4 Las cuentas de servicio se documentan con propietario, propósito y fecha de revisión; su contraseña se rota cada 180 días.

## 5. Bloqueo y recuperación

5.1 Tras 8 intentos fallidos la cuenta se bloquea 30 minutos. El desbloqueo automático no aplica a cuentas privilegiadas.

5.2 La recuperación de acceso se valida con el servicio de ayuda mediante videollamada y documento de identidad.

5.3 El servicio de ayuda nunca solicita la contraseña ni el código MFA. Si alguien lo pide, debe reportarse a security@grupobahia.com.

## 6. Excepciones y revisión

6.1 Las excepciones se solicitan por escrito, tienen fecha de caducidad y se aprueban por el responsable de Seguridad.

6.2 Seguridad revisa los accesos privilegiados cada trimestre y ejecuta una campaña de concienciación anual.

6.3 El incumplimiento de esta política se trata como incidente de seguridad y puede conllevar retirada inmediata de accesos.
