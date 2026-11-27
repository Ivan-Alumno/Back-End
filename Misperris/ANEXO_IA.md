# Anexo IA: seguridad y sincronización offline

Este anexo documenta los prompts solicitados por la evaluación, las recomendaciones resultantes y su aplicación en la API de Misperris.

## Recomendaciones de seguridad para JSON masivo

**Prompt utilizado**

> Recomendaciones de seguridad al procesar archivos JSON masivos en Django.

**Recomendaciones aplicadas**

- Validar que la entidad solicitada pertenezca a una lista permitida; la API acepta `mascotas`, `clientes` y `solicitudes_adopcion`.
- Limitar el tamaño de la solicitud y del archivo a 1 MB, y cada lote a 100 registros.
- Validar JSON, estructura y campos de cada registro con los serializers antes de insertar.
- Guardar el lote dentro de una transacción atómica para evitar inserciones parciales.
- Exigir un `offline_id` UUID estable y único por registro para que los reintentos no creen filas duplicadas.
- Aplicar unicidad al correo de cliente y a la solicitud pendiente por pareja cliente-mascota; los nombres descriptivos no se usan como identificadores.
- Identificar de forma determinista los lotes offline para no crear varias entradas pendientes al reenviar el mismo archivo.
- Exigir autenticación JWT en el endpoint de sincronización.
- Devolver errores de validación explícitos cuando el archivo, la entidad o los registros no sean válidos.

Estas medidas están implementadas en `MascotasAPI/views.py`, `MascotasAPI/serializers.py` y `Database/settings.py`.

## Optimización de la inserción masiva

**Prompt utilizado**

> Diseña una carga masiva segura en Django REST Framework para recibir registros JSON offline, validar todos los registros antes de guardar y evitar inserciones parciales. Considera límites de tamaño y cantidad, entidades permitidas y transacciones.

**Refactorización aplicada**

- Se centraliza la selección del serializer por entidad en un diccionario permitido, evitando resolver modelos arbitrarios enviados por el cliente.
- Se procesa el lote con un serializer configurado con `many=True` y se valida completo antes de llamar a `save()`.
- La inserción se ejecuta en `transaction.atomic()`; un conflicto de integridad revierte la transacción y responde con estado HTTP 409.
- Los IDs de sincronización se verifican contra el lote y la base de datos antes de guardar; las restricciones únicas de la base de datos protegen también frente a solicitudes concurrentes.
- Se limita la cantidad y el tamaño de la carga para reducir el consumo de recursos.
- La respuesta informa la entidad procesada, el total insertado y los identificadores creados.

**Endpoint**

`POST /api/sync/`, autenticado mediante `Authorization: Bearer <access_token>`. Se acepta JSON directo o un archivo multipart, como se describe en la sección “API REST y sincronización offline” del README.
