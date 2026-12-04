# Guía práctica de la API de Misperris

Guía paso a paso para practicar la API con Thunder Client y preparar la demostración. Thunder Client es una extensión de VS Code; no es una página del proyecto ni usa automáticamente la sesión abierta en el navegador.

**Para memorizar:** obtener token → configurar Bearer → probar CRUD → enviar JSON → si MySQL cae, revisar e importar el lote pendiente al recuperarse.

## 1. Preparar Django

1. Inicia MySQL desde XAMPP.

2. Usa un administrador existente o crea uno para la API:
   `python manage.py crear_administrador_web TU_USUARIO correo@example.com`

   El comando solicita una contraseña en la terminal. También se puede usar un usuario con acceso al Admin de Django.

3. Si no tienes Thunder Client, instálalo desde Extensiones de VS Code (`Ctrl+Shift+X`): 
  busca **Thunder Client**. Ábrelo desde su icono en la barra lateral y selecciona **New Request**.

## 2. Obtener un JWT

Crea una solicitud en Thunder Client:

- Método: `POST`
- URL: `http://127.0.0.1:8000/api/token/`
- **Body → JSON:**

  {
    "username": "TU_USUARIO",
    "password": "TU_CONTRASEÑA"
  }

Presiona `Send`. Copia el valor `access` de la respuesta.
El endpoint de tokens acepta administradores; una cuenta cliente normal no tiene acceso a la API administrativa.

La raíz `http://127.0.0.1:8000/api/` muestra los enlaces a mascotas, clientes y solicitudes cuando usas un Bearer token válido o ya iniciaste sesión en la web como administrador. No muestra el token. Sin sesión de administrador ni Bearer token responde `401` con `Authentication credentials were not provided.`. Para operar los endpoints desde Thunder Client sigue usando Bearer; la sesión web no se envía automáticamente desde Thunder Client.

Para cada solicitud protegida:

1. Abre la pestaña `Auth`.
2. Selecciona `Bearer`.
3. Pega el valor `access`.

El access token dura 30 minutos: Si caduca, envía `POST` a `http://127.0.0.1:8000/api/token/refresh/` con:

{
  "refresh": "TU_REFRESH_TOKEN"
}

Usa el nuevo valor `access` en las solicitudes siguientes.

## 3. IDs estables para evitar duplicados

Cada registro que se crea por la API debe incluir un `offline_id` UUID. Genéralo en la terminal integrada de VS Code:

1. Abre **Terminal → New Terminal**.
2. Comprueba que la terminal diga **PowerShell**. Si muestra otro tipo, usa la flecha junto al botón `+` y selecciona **PowerShell**.
3. Escribe y ejecuta:

   ```powershell
   [guid]::NewGuid().ToString()
   ```

4. Copia el UUID que aparece y pégalo como valor de `"offline_id"` en el JSON de Thunder Client. Por ejemplo:

   ```json
   {
     "offline_id": "d6fb3b9c-9e7c-4452-bf55-7d45f79284de"
   }
   ```

No escribas el comando en Thunder Client: no tiene una consola de PowerShell. Tampoco necesitas cambiar de carpeta para generar el UUID.

- Genera un UUID distinto para cada registro nuevo.
- Guarda ese UUID dentro del JSON del registro.
- Si vuelves a enviar el mismo registro, conserva su `offline_id`; no generes otro.
- No uses el nombre de la mascota como identificador: dos mascotas pueden llamarse igual.

La base de datos rechaza un `offline_id` ya usado.
Un mismo correo no se puede asignar a dos clientes
Tampoco se puede repetir una solicitud pendiente para la misma pareja cliente-mascota.

## 4. Probar un CRUD de mascotas

Primero consulta la lista:
- Método: `GET`
- URL: `http://127.0.0.1:8000/api/mascotas/`
- Auth: Bearer con el `access`

Para crear una mascota:
- Método: `POST`
- URL: `http://127.0.0.1:8000/api/mascotas/`
- Auth: Bearer
- **Body → JSON:**

  ```json
  {
    "offline_id": "d6fb3b9c-9e7c-4452-bf55-7d45f79284de",
    "nombre": "Luna",
    "raza": "Mestiza",
    "sexo": "H",
    "Edad": 2,
    "descripcion": "Mascota de prueba",
    "estado_adopcion": "disponible",
    "adoptado_por": null
  }```

Usa un UUID nuevo para tu registro. Guarda el `id` de la respuesta.

Con ese `id` puedes:
- Consultar: `GET http://127.0.0.1:8000/api/mascotas/ID/`
- Reemplazar todos los campos: `PUT http://127.0.0.1:8000/api/mascotas/ID/`
- Editar parcialmente: `PATCH http://127.0.0.1:8000/api/mascotas/ID/`
- Borrar: `DELETE http://127.0.0.1:8000/api/mascotas/ID/`

En un `PUT`, envía todos los campos editables y conserva el `offline_id` original. No incluyas `id` ni `añadido`:
  ```json
  {
    "offline_id": "d6fb3b9c-9e7c-4452-bf55-7d45f79284de",
    "nombre": "Luna actualizada",
    "raza": "Mestiza",
    "sexo": "H",
    "Edad": 2,
    "descripcion": "Descripción actualizada",
    "estado_adopcion": "disponible",
    "adoptado_por": null
  }

En un `PATCH` envía solo los campos que cambian:
  {"descripcion": "Descripción actualizada"}`


El `offline_id` identifica el registro y no se debe cambiar.
Los nombres, razas y otros campos descriptivos sí pueden repetirse.
Los endpoints de clientes y solicitudes son `/api/clientes/` y `/api/solicitudes-adopcion/`.


## 5. Preparar el JSON offline
Crea un archivo `datos_offline.json` con una lista de registros. Cada registro debe tener su propio `offline_id`:

```json
[
  {
    "offline_id": "9e006bb5-5a6e-42d2-b453-45f3ab158fc3",
    "nombre": "Sol",
    "raza": "Mestiza",
    "sexo": "H",
    "Edad": 1,
    "descripcion": "Registro tomado sin conexión",
    "estado_adopcion": "disponible",
    "adoptado_por": null
  },
  {
    "offline_id": "bd0f2620-e520-45be-901f-9f4fac63d9a3",
    "nombre": "Sol",
    "raza": "Labrador",
    "sexo": "M",
    "Edad": 3,
    "descripcion": "Otro registro; puede tener el mismo nombre",
    "estado_adopcion": "disponible",
    "adoptado_por": null
  }
]```

## 6. Enviar el archivo a sincronización

En Thunder Client configura:

- Método: `POST`
- URL: `http://127.0.0.1:8000/api/sync/`
- Auth: Bearer con el `access`
- **Body → Form**
  - `entidad`: tipo **Text**, valor `mascotas`
  - `archivo`: tipo **File**, selecciona `datos_offline.json`

Con MySQL encendido, una respuesta `201 Created` confirma que se insertó el lote.
Comprueba los registros con otro `GET /api/mascotas/`. La carga admite hasta 100 registros y 1 MB;
El lote se valida antes de insertar, sin guardados parciales.

También se puede enviar JSON directamente, sin archivo:

```json
{
  "entidad": "mascotas",
  "registros": [
    {
      "offline_id": "9e006bb5-5a6e-42d2-b453-45f3ab158fc3",
      "nombre": "Sol",
      "raza": "Mestiza",
      "sexo": "H",
      "Edad": 1,
      "descripcion": "Registro tomado sin conexión",
      "estado_adopcion": "disponible",
      "adoptado_por": null
    }
  ]
}
```

## 7. Simular que MySQL se cae durante el POST

Este ejercicio apaga MySQL, no Django:

1. Con Django todavía funcionando, apaga MySQL en XAMPP.
2. Para enviar varios registros, envía el archivo o el JSON envuelto en `entidad` y `registros` a `POST /api/sync/` con su Bearer token. Para crear un solo registro, también puedes usar `POST /api/mascotas/`, `POST /api/clientes/` o `POST /api/solicitudes-adopcion/` con el objeto JSON individual correspondiente.
3. La respuesta esperada es `503` con `"encolado": true`. El archivo quedó guardado localmente; todavía no está insertado en las tablas.
4. **No vuelvas a enviar el archivo.** Espera a recuperar MySQL.
5. Enciende MySQL en XAMPP y abre o actualiza el panel `/gestion/envios-pendientes/` con una cuenta administradora.
6. El primer acceso después de recuperar la conexión transfiere el lote local a la lista de pendientes.
7. En el lote de la API, pulsa **Validar e importar**. Si los datos son válidos, se insertan y el envío pasa a estado guardado.
8. Comprueba los registros con `GET /api/mascotas/`.

Las creaciones CRUD individuales se encolan solo cuando se envían como JSON. Para adjuntar una foto, usa la API cuando MySQL esté disponible; la cola offline no conserva archivos de imagen.

Si recibes `"encolado": false`, el lote no se pudo guardar localmente; no asumas que se conservará. Corrige el problema o vuelve a intentar después de recuperar la conexión. Un lote con UUID o correo ya utilizado no se importa dos veces; quedará con un error de validación para que lo revises.

## 8. Respuestas que conviene recordar

| Código | Significado |
|---|---|
| `201` | Registro o lote creado correctamente. |
| `400` | JSON inválido, campos incorrectos o ID/correo duplicado. |
| `401` | Falta un token válido, expiró o las credenciales no corresponden a un administrador. |
| `403` | La cuenta autenticada no tiene permiso de administrador. |
| `409` | Conflicto con datos existentes o una relación protegida. |
| `503` con `encolado: true` | MySQL no estaba disponible y el POST quedó guardado localmente. |
| `503` con `encolado: false` | El POST no se guardó localmente; revisa `detail`, que indica el motivo. |
