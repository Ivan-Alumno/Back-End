# Misperris

Aplicación Django para gestionar clientes y mascotas disponibles para adopción.

## Configuración local (Windows / PowerShell)

1. Instalación de las dependencias:
   `python -m pip install -r dependencias.txt`

2. Inicia MySQL desde XAMPP. 
   La configuración local usa la base `MisperrisDB`,
   el usuario `root` y la contraseña vacía.

3. Aplicar las migraciones:
   `python manage.py makemigrations`
   `python manage.py migrate`
   `python manage.py showmigrations`


4. Crea un superusuario si todavía no existe.
   Este comando solicita la contraseña de forma interactiva y no la guarda en el código:

   `python manage.py createsuperuser`

   Si existe inicia sesión o restablece su clave con
   `python manage.py changepassword Administrador`.

5. Inicia el servidor y entra al panel:
   python manage.py runserver

   Abre `http://127.0.0.1:8000/gestion/` para el panel privado del sitio. El
   Admin estándar de Django conserva la ruta definida en `Database/urls.py`.

6. Para crear una cuenta de rol administrador web desde PowerShell usa lo siguiente:

   `python manage.py crear_administrador_web nombre_usuario correo@example.com`

   El comando solicita la contraseña de manera interactiva, valida su seguridad y asigna permisos de gestión de clientes, mascotas y solicitudes. Los administradores creados con este comando no necesitan ser superusuarios ni acceder al Admin estándar de Django.

## Administración y permisos

Los modelos `Mascotas` y `Clientes` están registrados con búsqueda, filtros, paginación y formularios agrupados.

Los usuarios anónimos no pueden entrar al panel.
Las mascotas se agregan y modifican, incluyendo su fotografía.

En Admin se puede asignar un cliente desde la ficha de la mascota o seleccionar mascotas ya registradas desde la ficha del cliente.
En Clientes, las mascotas ya adoptadas aparecen junto a los datos del cliente y las disponibles se muestran aparte como casillas de selección; si no hay mascotas disponibles, se muestra `--`. Desde Clientes no se pueden crear mascotas ni introducir sus datos. Al marcar una disponible, queda como **Adoptado** automáticamente; el Admin muestra el vínculo en ambas fichas y no permite eliminar a un cliente que tenga mascotas adoptadas.

En la ficha de una mascota, el cliente adoptante se elige con un desplegable que incluye `---------` para dejarla sin adoptante y disponible al guardar. Desde ese campo solo se puede consultar la ficha del cliente. Los formularios de clientes y usuarios del Admin aceptan extensiones de correo comunes (como `.com` y `.cl`) y códigos de país de dos letras. Esta comprobación valida el formato y previene injección de codigo.

## API REST y sincronización offline

El enlace **API** del encabezado abre el API Root en `/api/`. La raíz se puede consultar sin iniciar sesión; sus recursos y la sincronización son solo para administradores: superusuarios, usuarios con acceso al Admin de Django (`is_staff`) o miembros del grupo *Administradores del sitio*. Al iniciar sesión, esos administradores reciben automáticamente un access token, que se muestra en el API Root y dura 30 minutos. Para operar los endpoints se debe enviar ese token como Bearer; la sesión Django del sitio no sustituye al JWT.

Para usar la API desde una herramienta externa, envía el token como `Authorization: Bearer <access_token>`. También puedes solicitar un par de tokens con `POST /api/token/`, usando el nombre de usuario y contraseña de un administrador de Django. Renueva el access token con `POST /api/token/refresh/` y el refresh token. Las cuentas cliente usan la web para solicitar adopciones; no reciben acceso a los endpoints de administración ni pueden obtener JWT.

Los recursos CRUD están disponibles en `/api/mascotas/`, `/api/clientes/` y `/api/solicitudes-adopcion/`; admiten las operaciones estándar de ModelViewSet. La carga masiva está en `POST /api/sync/` y crea hasta 100 registros por envío, con validación completa antes de guardar en una transacción.

Cada registro enviado a la API debe incluir un `offline_id` UUID estable. Reutiliza el mismo ID si reintentas el envío: la base de datos rechaza ese registro repetido. Los campos descriptivos como el nombre de una mascota pueden repetirse. El `correo` del cliente es único y no se permiten solicitudes pendientes repetidas para la misma pareja `cliente-mascota`.

Para JSON directo, envía `{"entidad":"mascotas","registros":[...]}`. También puedes subir un archivo `.json` como campo `archivo` multipart, con la entidad en el formulario (`entidad=mascotas`) o dentro del JSON. Las entidades aceptadas son `mascotas`, `clientes` y `solicitudes_adopcion`; el límite de tamaño es 1 MB.

Los endpoints CRUD y de sincronización requieren un JWT válido y autorización de administrador. Las páginas web continúan usando las sesiones Django.

Si MySQL se desconecta durante `POST /api/sync/`, la API conserva localmente el lote JSON (máximo 1 MB y 100 registros) y responde `503` indicando que quedó en cola. Cuando la conexión vuelve, una solicitud posterior transfiere el lote a `db_envios_fuera_de_linea`; en `/gestion/envios-pendientes/`, un administrador puede validarlo e importarlo o descartarlo. Los envíos fallidos de formularios web siguen conservándose para revisión y no se vuelven a ejecutar al guardarlos. Los encabezados de autorización nunca se guardan en la cola. Asegúrate de ejecutar las migraciones para crear la tabla.

