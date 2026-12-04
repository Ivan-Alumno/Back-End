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

El enlace **API** del encabezado abre el API Root en `/api/`. Sin una sesión de administrador o un Bearer token válido, DRF responde con `Authentication credentials were not provided.`. Los administradores que ya iniciaron sesión en la web pueden ver allí los enlaces a mascotas, clientes y solicitudes de adopción; el token nunca se muestra y la sesión web no sustituye al JWT para operar los endpoints. Los recursos y la sincronización son solo para administradores: superusuarios, usuarios con acceso al Admin de Django (`is_staff`) o miembros del grupo *Administradores del sitio*.

Para usar la API desde una herramienta externa, envía el token como `Authorization: Bearer <access_token>`. También puedes solicitar un par de tokens con `POST /api/token/`, usando el nombre de usuario y contraseña de un administrador de Django. Renueva el access token con `POST /api/token/refresh/` y el refresh token. Las cuentas cliente usan la web para solicitar adopciones; no reciben acceso a los endpoints de administración ni pueden obtener JWT.

Los recursos CRUD están disponibles en `/api/mascotas/`, `/api/clientes/` y `/api/solicitudes-adopcion/`; admiten las operaciones estándar de ModelViewSet. La carga masiva está en `POST /api/sync/` y crea hasta 100 registros por envío, con validación completa antes de guardar en una transacción.

Cada registro enviado a la API debe incluir un `offline_id` UUID estable. Reutiliza el mismo ID si reintentas el envío: la base de datos rechaza ese registro repetido. Los campos descriptivos como el nombre de una mascota pueden repetirse. El `correo` del cliente es único y no se permiten solicitudes pendientes repetidas para la misma pareja `cliente-mascota`.

Para JSON directo, envía `{"entidad":"mascotas","registros":[...]}`. También puedes subir un archivo `.json` como campo `archivo` multipart, con la entidad en el formulario (`entidad=mascotas`) o dentro del JSON. Las entidades aceptadas son `mascotas`, `clientes` y `solicitudes_adopcion`; el límite de tamaño es 1 MB.

Los endpoints CRUD y de sincronización requieren un JWT válido y autorización de administrador. Las páginas web continúan usando las sesiones Django.

Si MySQL se desconecta durante un POST, los datos se escriben en archivos JSON dentro de la cola local. La sincronización API admite hasta 1 MB y 100 registros; los formularios web conservan los campos y archivos adjuntos de hasta 5 MB. Cuando MySQL vuelve, la siguiente solicitud transfiere esos JSON a `db_envios_fuera_de_linea`. En `/gestion/envios-pendientes/`, un administrador puede validar e importar registros, solicitudes de adopción y formularios de mascotas/clientes. Los registros de cuenta guardan la contraseña como hash; los intentos de inicio de sesión no almacenan la contraseña ni permiten iniciar sesión mientras MySQL está caído. Los envíos web requieren revisión e importación manual.

Si MySQL cae, Django sigue sirviendo la interfaz: el inicio, Adoptables y los formularios de inicio de sesión/registro conservan su diseño. La portada muestra un aviso genérico de disponibilidad limitada, sin explicar la causa técnica; los detalles quedan en el registro del servidor. Cada visita correcta al inicio o a Adoptables actualiza `offline_cache/adoptables.json` con las tres mascotas más recientes; sin conexión se muestran esos datos guardados, que pueden estar desactualizados. Las fotos siguen usando los archivos locales de `media/` y la imagen `Dificultades_tecnicas.jpg` reemplaza las fotos que falten. Las acciones POST que necesitan la base de datos se guardan en la cola JSON si el almacenamiento local está disponible y muestran el aviso de contingencia. Una lectura de otras secciones que dependen de la base de datos muestra una página de navegación alternativa, no detiene Django. Asegúrate de ejecutar las migraciones para crear la tabla de envíos pendientes.

