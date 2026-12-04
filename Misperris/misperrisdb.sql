-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Servidor: 127.0.0.1
-- Tiempo de generación: 04-12-2026 a las 18:38:00
-- Versión del servidor: 11.8.9-MariaDB
-- Versión de PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `misperrisdb`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auth_group`
--

CREATE TABLE `auth_group` (
  `id` int(11) NOT NULL,
  `name` varchar(150) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `auth_group`
--

INSERT INTO `auth_group` (`id`, `name`) VALUES
(1, 'Administradores del sitio');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auth_group_permissions`
--

CREATE TABLE `auth_group_permissions` (
  `id` bigint(20) NOT NULL,
  `group_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `auth_group_permissions`
--

INSERT INTO `auth_group_permissions` (`id`, `group_id`, `permission_id`) VALUES
(6, 1, 25),
(7, 1, 26),
(8, 1, 27),
(9, 1, 28),
(10, 1, 29),
(11, 1, 30),
(12, 1, 31),
(1, 1, 32),
(2, 1, 33),
(3, 1, 34),
(4, 1, 35),
(5, 1, 36);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auth_permission`
--

CREATE TABLE `auth_permission` (
  `id` int(11) NOT NULL,
  `name` varchar(255) NOT NULL,
  `content_type_id` int(11) NOT NULL,
  `codename` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `auth_permission`
--

INSERT INTO `auth_permission` (`id`, `name`, `content_type_id`, `codename`) VALUES
(1, 'Can add log entry', 1, 'add_logentry'),
(2, 'Can change log entry', 1, 'change_logentry'),
(3, 'Can delete log entry', 1, 'delete_logentry'),
(4, 'Can view log entry', 1, 'view_logentry'),
(5, 'Can add permission', 2, 'add_permission'),
(6, 'Can change permission', 2, 'change_permission'),
(7, 'Can delete permission', 2, 'delete_permission'),
(8, 'Can view permission', 2, 'view_permission'),
(9, 'Can add group', 3, 'add_group'),
(10, 'Can change group', 3, 'change_group'),
(11, 'Can delete group', 3, 'delete_group'),
(12, 'Can view group', 3, 'view_group'),
(13, 'Can add user', 4, 'add_user'),
(14, 'Can change user', 4, 'change_user'),
(15, 'Can delete user', 4, 'delete_user'),
(16, 'Can view user', 4, 'view_user'),
(17, 'Can add content type', 5, 'add_contenttype'),
(18, 'Can change content type', 5, 'change_contenttype'),
(19, 'Can delete content type', 5, 'delete_contenttype'),
(20, 'Can view content type', 5, 'view_contenttype'),
(21, 'Can add session', 6, 'add_session'),
(22, 'Can change session', 6, 'change_session'),
(23, 'Can delete session', 6, 'delete_session'),
(24, 'Can view session', 6, 'view_session'),
(25, 'Can add Cliente', 7, 'add_clientes'),
(26, 'Can change Cliente', 7, 'change_clientes'),
(27, 'Can delete Cliente', 7, 'delete_clientes'),
(28, 'Can view Cliente', 7, 'view_clientes'),
(29, 'Can add Mascota', 8, 'add_mascotas'),
(30, 'Can change Mascota', 8, 'change_mascotas'),
(31, 'Can delete Mascota', 8, 'delete_mascotas'),
(32, 'Can view Mascota', 8, 'view_mascotas'),
(33, 'Can add Solicitud de adopción', 9, 'add_solicitudadopcion'),
(34, 'Can change Solicitud de adopción', 9, 'change_solicitudadopcion'),
(35, 'Can delete Solicitud de adopción', 9, 'delete_solicitudadopcion'),
(36, 'Can view Solicitud de adopción', 9, 'view_solicitudadopcion'),
(37, 'Can add Envío pendiente por conexión', 10, 'add_offlinesubmission'),
(38, 'Can change Envío pendiente por conexión', 10, 'change_offlinesubmission'),
(39, 'Can delete Envío pendiente por conexión', 10, 'delete_offlinesubmission'),
(40, 'Can view Envío pendiente por conexión', 10, 'view_offlinesubmission');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auth_user`
--

CREATE TABLE `auth_user` (
  `id` int(11) NOT NULL,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `auth_user`
--

INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES
(2, 'pbkdf2_sha256$1500000$VzmxDu22IizR1YBxttQ3dQ$7RtT9+MyXGoZTTjUowYZwSPwU6PCoMBrAFQTCKXC5VM=', '2026-11-27 01:37:20.243040', 1, 'Administrador', '', '', 'Administrador@misperris.cl', 1, 1, '2026-10-29 23:19:51.018249'),
(15, 'pbkdf2_sha256$1500000$6JBURFA3sjqJGE70AaWl7U$gToIpImQFIuz1njqmSzw3HwTPRCM7rVuIOD1Qy5CF9U=', '2026-11-26 20:49:53.584256', 0, 'usuario', '', '', 'usuario@ghj.cl', 0, 1, '2026-11-26 20:37:10.508710'),
(16, 'pbkdf2_sha256$1500000$ZjojJIQCwesEFzc1QGkvve$hzh9UBDHAFpfUScNQWXB+IXEjCbFbiHygIqYXgeAEjY=', '2026-12-04 17:35:41.637016', 1, 'Admin_Perris', '', '', 'Perris@misperris.cl', 0, 1, '2026-11-26 20:42:19.000000'),
(17, 'pbkdf2_sha256$1500000$h6pWqdydWvZMWZb5oIuqx5$Ij27svIyGopXDwcazQtfTf8YkK3Sip/AkHz1tMy3yPU=', NULL, 0, 'Admin_prueba', '', '', 'APueba@Misperris.com', 0, 1, '2026-11-26 23:43:09.622222');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auth_user_groups`
--

CREATE TABLE `auth_user_groups` (
  `id` bigint(20) NOT NULL,
  `user_id` int(11) NOT NULL,
  `group_id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `auth_user_groups`
--

INSERT INTO `auth_user_groups` (`id`, `user_id`, `group_id`) VALUES
(3, 17, 1);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auth_user_user_permissions`
--

CREATE TABLE `auth_user_user_permissions` (
  `id` bigint(20) NOT NULL,
  `user_id` int(11) NOT NULL,
  `permission_id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `db_clientes`
--

CREATE TABLE `db_clientes` (
  `id` bigint(20) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `apellido_paterno` varchar(100) NOT NULL,
  `correo` varchar(254) NOT NULL,
  `telefono` varchar(15) NOT NULL,
  `direccion` longtext NOT NULL,
  `apellido_materno` varchar(100) NOT NULL,
  `usuario_id` int(11) DEFAULT NULL,
  `offline_id` uuid NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `db_clientes`
--

INSERT INTO `db_clientes` (`id`, `nombre`, `apellido_paterno`, `correo`, `telefono`, `direccion`, `apellido_materno`, `usuario_id`, `offline_id`) VALUES
(1, 'Tabita', 'Hernandez', 'Tabita@gmail.com', '+123456789', 'asdadsad', 'Pereira', NULL, 'e1508b70-8bd4-4c5a-8bda-317a128033bf'),
(3, 'Matías', 'Vega', 'adoptante02@example.com', '56981877872', 'Calle de prueba 2, Santiago', 'Soto', NULL, 'b9fa442d-2581-4049-b0fa-92058e16e351'),
(5, 'Benjamín', 'Silva', 'adoptante04@example.com', '56988458430', 'Calle de prueba 4, Santiago', 'Lagos', NULL, 'e0d661b9-0d17-4f51-a339-9d86dae0971c'),
(6, 'Isidora', 'Herrera', 'adoptante05@example.com', '56982010552', 'Calle de prueba 5, Santiago', 'Pérez', NULL, '260db380-ab5c-4b2d-8daa-0fd0ea0544ec'),
(8, 'Florencia', 'Contreras', 'adoptante07@example.com', '56944617000', 'Calle de prueba 7, Santiago', 'Reyes', NULL, '344c446d-a01c-4f9e-80f6-ca3ddb3070e5'),
(10, 'Antonia', 'Sepúlveda', 'adoptante09@example.com', '56936430940', 'Calle de prueba 9, Santiago', 'Mella', NULL, '52f05cd3-8f41-47bf-b283-7cf0027f9fa5');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `db_envios_fuera_de_linea`
--

CREATE TABLE `db_envios_fuera_de_linea` (
  `id` uuid NOT NULL,
  `received_at` datetime(6) NOT NULL,
  `method` varchar(10) NOT NULL,
  `path` varchar(500) NOT NULL,
  `payload` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL CHECK (json_valid(`payload`)),
  `estado` varchar(12) NOT NULL,
  `reviewed_at` datetime(6) DEFAULT NULL,
  `reviewed_by_id` int(11) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `db_envios_fuera_de_linea`
--

INSERT INTO `db_envios_fuera_de_linea` (`id`, `received_at`, `method`, `path`, `payload`, `estado`, `reviewed_at`, `reviewed_by_id`) VALUES
('bb2c8918-d138-475f-92c8-231de3290875', '2026-11-27 01:06:01.939861', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:18:33.861920', 2),
('f5d9ba17-41b4-5918-9dfb-3271282facce', '2026-11-27 01:50:15.154171', 'POST', '/api/clientes/', '{}', 'descartada', '2026-11-27 01:51:40.723575', 2),
('078b3f76-1717-4374-91e8-382275056bbd', '2026-11-27 00:48:54.356538', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:04:00.556320', 2),
('378a6da2-a4d3-5a41-aa8e-4a1ebaf334bd', '2026-11-27 01:03:17.087360', 'POST', '/api/sync/', '{\"type\": \"api_sync\", \"entidad\": \"mascotas\", \"registros\": [{\"offline_id\": \"d6fb3b9c-9e3c-4452-bf45-7d45f79284de\", \"nombre\": \"Poto\", \"raza\": \"Mestiza\", \"sexo\": \"H\", \"Edad\": 1, \"descripcion\": \"Mascota de prueba2\", \"estado_adopcion\": \"disponible\", \"adoptado_por\": null}]}', 'guardada', '2026-11-27 01:04:06.192610', 2),
('e51c31c8-a16f-4496-8280-759eb7bba5db', '2026-11-27 00:47:28.970152', 'POST', '/cuenta/iniciar-sesion/', '{}', 'descartada', '2026-11-27 00:47:57.713398', 2),
('4aa8f51f-f80e-420b-bf87-75e13fe85a9a', '2026-11-27 01:00:53.540111', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:03:57.963811', 2),
('73122439-7838-414c-bcae-9b14c68bab23', '2026-12-04 16:57:28.254602', 'POST', '/cuenta/registro/', '{\"type\": \"web_registration\", \"fields\": {\"username\": \"testoffline\", \"correo\": \"asdasd@assdasd.cl\", \"nombre\": \"adads\", \"apellido_paterno\": \"dasdsd\", \"apellido_materno\": \"asdadasd\", \"telefono\": \"1231214124\", \"direccion\": \"asdad\"}, \"password_hash\": \"pbkdf2_sha256$1500000$k5MygpSAOLoSLD2gtCyjLA$aJpwJh7HBU41gcOc1+ZLkoG3D3/PkB9LkKnrTvrnKNM=\"}', 'pendiente', NULL, NULL),
('6029c842-617b-4526-987e-9d6e79f97282', '2026-11-27 00:46:06.206127', 'POST', '/api/mascotas/', '{\"fields\": {}, \"uploads\": []}', 'guardada', '2026-11-27 00:48:15.175034', 2),
('d469dc9a-ded1-4a41-a769-b5de0fdae349', '2026-11-27 01:14:12.805627', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:18:32.428874', 2),
('5ba41869-59ad-45c6-b103-b6fc11305d06', '2026-11-27 01:11:13.706352', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:18:33.314707', 2),
('0a3ba43d-efc1-527f-b037-c0385bda87bb', '2026-11-27 01:25:15.502929', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:25:49.220459', 2),
('6fa2fa0a-e5c1-50e8-a1d4-d7042070d41b', '2026-11-27 01:29:27.653890', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:30:33.128839', 2),
('f45db09e-3ced-580e-a3c7-d846730bb6e2', '2026-11-27 01:30:50.021967', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:32:08.135692', 2),
('0506cc69-9658-5cc6-ad30-da84e74639e5', '2026-11-27 01:46:32.720484', 'POST', '/api/mascotas/', '{\"type\": \"api_sync\", \"entidad\": \"mascotas\", \"registros\": [{\"offline_id\": \"4455f566-f2b1-4e27-a993-f23b02c4883f\", \"nombre\": \"Poka\", \"raza\": \"Mestiza\", \"sexo\": \"D\", \"Edad\": \"0.3\", \"descripcion\": \"Mascota de prueba 3\", \"estado_adopcion\": \"disponible\", \"adoptado_por\": null}]}', 'guardada', '2026-11-27 01:46:56.425252', 2),
('88318a82-66de-595c-9a8a-e0418c236b76', '2026-11-27 01:37:43.406749', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:42:39.065281', 2),
('c986ad78-d8a6-482c-beab-f061582aec06', '2026-11-27 01:02:55.172153', 'POST', '/api/mascotas/', '{}', 'descartada', '2026-11-27 01:03:55.923597', 2);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `db_mascotas`
--

CREATE TABLE `db_mascotas` (
  `id` bigint(20) NOT NULL,
  `nombre` varchar(50) NOT NULL,
  `raza` varchar(100) NOT NULL,
  `sexo` varchar(1) NOT NULL,
  `Edad` decimal(5,1) NOT NULL,
  `descripcion` longtext NOT NULL,
  `foto` varchar(100) NOT NULL,
  `añadido` datetime(6) NOT NULL,
  `estado_adopcion` varchar(10) NOT NULL,
  `adoptado_por_id` bigint(20) DEFAULT NULL,
  `offline_id` uuid NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `db_mascotas`
--

INSERT INTO `db_mascotas` (`id`, `nombre`, `raza`, `sexo`, `Edad`, `descripcion`, `foto`, `añadido`, `estado_adopcion`, `adoptado_por_id`, `offline_id`) VALUES
(4, 'Rocky', 'Pastor alemán', 'M', 3.0, 'Leal y atento, necesita espacio para jugar.', 'Mascotas/p2.jpg', '2026-10-30 00:42:09.821522', 'disponible', NULL, '17b4f523-9367-4e93-b572-dcbc0d33b280'),
(9, 'Kira', 'Mestiza', 'D', 0.3, 'Cachorra curiosa que busca una familia responsable.', 'Mascotas/perro3.jpg', '2026-10-30 00:42:09.824895', 'disponible', NULL, 'f8dc8105-86c8-43c1-991b-ed487e2c1794'),
(10, 'Bruno', 'Golden retriever', 'M', 5.0, 'Noble y paciente, disfruta la compañía.', 'Mascotas/p1.jpg', '2026-10-30 00:42:09.825444', 'disponible', NULL, 'c606a854-de94-42e9-a342-522e85948715');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `db_solicitudes_adopcion`
--

CREATE TABLE `db_solicitudes_adopcion` (
  `id` bigint(20) NOT NULL,
  `estado` varchar(10) NOT NULL,
  `solicitada` datetime(6) NOT NULL,
  `cliente_id` bigint(20) NOT NULL,
  `mascota_id` bigint(20) NOT NULL,
  `offline_id` uuid NOT NULL,
  `pending_key` varchar(64) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `django_admin_log`
--

CREATE TABLE `django_admin_log` (
  `id` int(11) NOT NULL,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext DEFAULT NULL,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint(5) UNSIGNED NOT NULL CHECK (`action_flag` >= 0),
  `change_message` longtext NOT NULL,
  `content_type_id` int(11) DEFAULT NULL,
  `user_id` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `django_admin_log`
--

INSERT INTO `django_admin_log` (`id`, `action_time`, `object_id`, `object_repr`, `action_flag`, `change_message`, `content_type_id`, `user_id`) VALUES
(1, '2026-10-30 00:44:15.237331', '1', 'nombre_usuario', 3, '', 4, 2),
(2, '2026-10-30 00:45:34.645657', '10', 'Bruno', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(3, '2026-10-30 00:45:46.116466', '7', 'Canela', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(4, '2026-10-30 00:45:53.679742', '9', 'Kira', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(5, '2026-10-30 00:47:08.529381', '5', 'Luna', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(6, '2026-10-30 00:47:19.698460', '8', 'Max', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(7, '2026-10-30 00:47:42.548861', '3', 'Mora', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(8, '2026-10-30 00:47:52.628477', '1', 'Nube', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(9, '2026-10-30 00:48:15.244144', '4', 'Rocky', 2, '[{\"changed\": {\"fields\": [\"Foto de la mascota\"]}}]', 8, 2),
(10, '2026-10-30 00:48:32.613468', '2', 'Toby', 3, '', 8, 2),
(11, '2026-11-26 19:49:09.271172', '72fe2833-c2b6-4c03-b84f-dc4193825de0', '/gestion/clientes/nuevo/ (Guardada)', 2, '[]', 10, 2),
(12, '2026-11-26 19:49:15.419008', '72fe2833-c2b6-4c03-b84f-dc4193825de0', '/gestion/clientes/nuevo/ (Guardada)', 2, '[]', 10, 2),
(13, '2026-11-26 20:41:11.532628', '5', 'adoptante01', 3, '', 4, 2),
(14, '2026-11-26 20:41:11.532681', '6', 'adoptante02', 3, '', 4, 2),
(15, '2026-11-26 20:41:11.532711', '7', 'adoptante03', 3, '', 4, 2),
(16, '2026-11-26 20:41:11.532730', '8', 'adoptante04', 3, '', 4, 2),
(17, '2026-11-26 20:41:11.532750', '9', 'adoptante05', 3, '', 4, 2),
(18, '2026-11-26 20:41:11.532768', '10', 'adoptante06', 3, '', 4, 2),
(19, '2026-11-26 20:41:11.532785', '11', 'adoptante07', 3, '', 4, 2),
(20, '2026-11-26 20:41:11.532807', '12', 'adoptante08', 3, '', 4, 2),
(21, '2026-11-26 20:41:11.532826', '13', 'adoptante09', 3, '', 4, 2),
(22, '2026-11-26 20:41:11.532844', '14', 'adoptante10', 3, '', 4, 2),
(23, '2026-11-26 20:41:11.532865', '3', 'Pablita', 3, '', 4, 2),
(24, '2026-11-26 20:41:11.532884', '4', 'Perris_Admin', 3, '', 4, 2),
(25, '2026-11-26 20:42:19.799838', '16', 'Admin_Perris', 1, '[{\"added\": {}}]', 4, 2),
(26, '2026-11-26 20:42:56.721184', '16', 'Admin_Perris', 2, '[{\"changed\": {\"fields\": [\"Staff status\"]}}]', 4, 2),
(27, '2026-11-26 20:44:14.929065', '16', 'Admin_Perris', 2, '[{\"changed\": {\"fields\": [\"Staff status\", \"Superuser status\"]}}]', 4, 2);

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `django_content_type`
--

CREATE TABLE `django_content_type` (
  `id` int(11) NOT NULL,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `django_content_type`
--

INSERT INTO `django_content_type` (`id`, `app_label`, `model`) VALUES
(1, 'admin', 'logentry'),
(3, 'auth', 'group'),
(2, 'auth', 'permission'),
(4, 'auth', 'user'),
(5, 'contenttypes', 'contenttype'),
(7, 'MascotasAPP', 'clientes'),
(8, 'MascotasAPP', 'mascotas'),
(10, 'MascotasAPP', 'offlinesubmission'),
(9, 'MascotasAPP', 'solicitudadopcion'),
(6, 'sessions', 'session');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `django_migrations`
--

CREATE TABLE `django_migrations` (
  `id` bigint(20) NOT NULL,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `django_migrations`
--

INSERT INTO `django_migrations` (`id`, `app`, `name`, `applied`) VALUES
(1, 'contenttypes', '0001_initial', '2026-10-29 23:13:59.278446'),
(2, 'auth', '0001_initial', '2026-10-29 23:13:59.600536'),
(3, 'MascotasAPP', '0001_initial', '2026-10-29 23:13:59.621479'),
(4, 'MascotasAPP', '0002_actualizar_clientes_y_fecha_mascota', '2026-10-29 23:13:59.691962'),
(5, 'MascotasAPP', '0003_alter_clientes_options_alter_mascotas_options_and_more', '2026-10-29 23:13:59.732519'),
(6, 'MascotasAPP', '0004_mascotas_estado_adopcion_alter_mascotas_edad_and_more', '2026-10-29 23:13:59.799627'),
(7, 'MascotasAPP', '0005_alter_mascotas_edad_alter_mascotas_sexo', '2026-10-29 23:13:59.838357'),
(8, 'MascotasAPP', '0006_mascotas_adoptado_por_alter_clientes_correo', '2026-10-29 23:13:59.874856'),
(9, 'MascotasAPP', '0007_clientes_usuario_solicitudadopcion', '2026-10-29 23:13:59.985360'),
(10, 'admin', '0001_initial', '2026-10-29 23:14:00.056026'),
(11, 'admin', '0002_logentry_remove_auto_add', '2026-10-29 23:14:00.062804'),
(12, 'admin', '0003_logentry_add_action_flag_choices', '2026-10-29 23:14:00.070024'),
(13, 'contenttypes', '0002_remove_content_type_name', '2026-10-29 23:14:00.120461'),
(14, 'auth', '0002_alter_permission_name_max_length', '2026-10-29 23:14:00.148794'),
(15, 'auth', '0003_alter_user_email_max_length', '2026-10-29 23:14:00.172198'),
(16, 'auth', '0004_alter_user_username_opts', '2026-10-29 23:14:00.180625'),
(17, 'auth', '0005_alter_user_last_login_null', '2026-10-29 23:14:00.209956'),
(18, 'auth', '0006_require_contenttypes_0002', '2026-10-29 23:14:00.212099'),
(19, 'auth', '0007_alter_validators_add_error_messages', '2026-10-29 23:14:00.221550'),
(20, 'auth', '0008_alter_user_username_max_length', '2026-10-29 23:14:00.247829'),
(21, 'auth', '0009_alter_user_last_name_max_length', '2026-10-29 23:14:00.269934'),
(22, 'auth', '0010_alter_group_name_max_length', '2026-10-29 23:14:00.293652'),
(23, 'auth', '0011_update_proxy_permissions', '2026-10-29 23:14:00.304383'),
(24, 'auth', '0012_alter_user_first_name_max_length', '2026-10-29 23:14:00.328117'),
(25, 'sessions', '0001_initial', '2026-10-29 23:14:00.354160'),
(26, 'MascotasAPP', '0008_offlinesubmission', '2026-11-26 13:31:54.811635'),
(27, 'MascotasAPP', '0009_offline_ids_and_uniqueness', '2026-11-26 23:34:29.377514');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `django_session`
--

CREATE TABLE `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `django_session`
--

INSERT INTO `django_session` (`session_key`, `session_data`, `expire_date`) VALUES
('99lwcgjce6rf01779cg7f9jycumpcr2b', '.eJxVjMsOgjAUBf_lrk3T521h6d5vaPo4CGogobAy_rshYaHbmcm8KaZ9G-PesMapUk-WLr8sp_LEfIj6SPN9EWWZt3XK4kjEaZu4LRWv69n-DcbURupJF4Si4VgZEyxXQMskCyQPPhQ3cMdKWQvPYMnWcQdjYDwgq84c6PMF1ww3Vg:1xWeUo:Om86hQZA34__iOSzGOJskbrblSpI0u5aek7S1Q_l_UI', '2026-12-10 18:47:02.835764'),
('gf2n6qbh85a6iqzfiy3b0qdvh401bvqj', '.eJxVjEEKwyAQAP-y5yJmNerm2HvfILorNW0xEJNT6d9LIIf2OjPMG2Latxr3XtY4C0yAcPllOfGztEPII7X7onhp2zpndSTqtF3dFimv69n-DWrqFSYYRMvgrRWDpH1Bm5NDtIZMkEQeDedRW0aSoIlGx0yGHYuYkB1ahs8XubU3FA:1xMarP:S9brhFryCFa_fhib-C1vQ5qkl09pPlwQX8bRtU6BIus', '2026-11-13 00:52:47.932984'),
('rffttne0f6e0azttd726d8qq9znktwfq', '.eJxVjEEOwiAQAP-yZ0OELgg9evcNZNkFqRqalPZk_Ltp0oNeZybzhkjbWuPW8xIngREQTr8sET9z24U8qN1nxXNblympPVGH7eo2S35dj_ZvUKlXGMHwUM4-o6DBgnjRWrNJRgeS7AJ7RyFwETIlJ2OlDDo5wmCdtdZLYvh8AeXoODg:1xMZrv:6DYYN_2FjI27ODbX-op2yRmJe7X0aLMVhE60tYUSI5E', '2026-11-12 23:49:15.474174');

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `auth_group`
--
ALTER TABLE `auth_group`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `name` (`name`);

--
-- Indices de la tabla `auth_group_permissions`
--
ALTER TABLE `auth_group_permissions`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  ADD KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`);

--
-- Indices de la tabla `auth_permission`
--
ALTER TABLE `auth_permission`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`);

--
-- Indices de la tabla `auth_user`
--
ALTER TABLE `auth_user`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- Indices de la tabla `auth_user_groups`
--
ALTER TABLE `auth_user_groups`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  ADD KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`);

--
-- Indices de la tabla `auth_user_user_permissions`
--
ALTER TABLE `auth_user_user_permissions`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  ADD KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`);

--
-- Indices de la tabla `db_clientes`
--
ALTER TABLE `db_clientes`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `db_clientes_offline_id_5e0820ba_uniq` (`offline_id`),
  ADD UNIQUE KEY `db_clientes_correo_69448d59_uniq` (`correo`),
  ADD UNIQUE KEY `usuario_id` (`usuario_id`);

--
-- Indices de la tabla `db_envios_fuera_de_linea`
--
ALTER TABLE `db_envios_fuera_de_linea`
  ADD PRIMARY KEY (`id`),
  ADD KEY `db_envios_fuera_de_linea_reviewed_by_id_2d2825d8_fk_auth_user_id` (`reviewed_by_id`);

--
-- Indices de la tabla `db_mascotas`
--
ALTER TABLE `db_mascotas`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `db_mascotas_offline_id_a30b1f93_uniq` (`offline_id`),
  ADD KEY `db_mascotas_adoptado_por_id_2deaca3f_fk_db_clientes_id` (`adoptado_por_id`);

--
-- Indices de la tabla `db_solicitudes_adopcion`
--
ALTER TABLE `db_solicitudes_adopcion`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `db_solicitudes_adopcion_offline_id_e6ecb5d5_uniq` (`offline_id`),
  ADD UNIQUE KEY `db_solicitudes_adopcion_pending_key_bcf9de26_uniq` (`pending_key`),
  ADD KEY `db_solicitudes_adopcion_cliente_id_1a46c090_fk_db_clientes_id` (`cliente_id`),
  ADD KEY `db_solicitudes_adopcion_mascota_id_f58d5e2d_fk_db_mascotas_id` (`mascota_id`);

--
-- Indices de la tabla `django_admin_log`
--
ALTER TABLE `django_admin_log`
  ADD PRIMARY KEY (`id`),
  ADD KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  ADD KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`);

--
-- Indices de la tabla `django_content_type`
--
ALTER TABLE `django_content_type`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`);

--
-- Indices de la tabla `django_migrations`
--
ALTER TABLE `django_migrations`
  ADD PRIMARY KEY (`id`);

--
-- Indices de la tabla `django_session`
--
ALTER TABLE `django_session`
  ADD PRIMARY KEY (`session_key`),
  ADD KEY `django_session_expire_date_a5c62663` (`expire_date`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `auth_group`
--
ALTER TABLE `auth_group`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `auth_group_permissions`
--
ALTER TABLE `auth_group_permissions`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT de la tabla `auth_permission`
--
ALTER TABLE `auth_permission`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=41;

--
-- AUTO_INCREMENT de la tabla `auth_user`
--
ALTER TABLE `auth_user`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=18;

--
-- AUTO_INCREMENT de la tabla `auth_user_groups`
--
ALTER TABLE `auth_user_groups`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

--
-- AUTO_INCREMENT de la tabla `auth_user_user_permissions`
--
ALTER TABLE `auth_user_user_permissions`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT de la tabla `db_clientes`
--
ALTER TABLE `db_clientes`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=13;

--
-- AUTO_INCREMENT de la tabla `db_mascotas`
--
ALTER TABLE `db_mascotas`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=23;

--
-- AUTO_INCREMENT de la tabla `db_solicitudes_adopcion`
--
ALTER TABLE `db_solicitudes_adopcion`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `django_admin_log`
--
ALTER TABLE `django_admin_log`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=28;

--
-- AUTO_INCREMENT de la tabla `django_content_type`
--
ALTER TABLE `django_content_type`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

--
-- AUTO_INCREMENT de la tabla `django_migrations`
--
ALTER TABLE `django_migrations`
  MODIFY `id` bigint(20) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=28;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `auth_group_permissions`
--
ALTER TABLE `auth_group_permissions`
  ADD CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  ADD CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`);

--
-- Filtros para la tabla `auth_permission`
--
ALTER TABLE `auth_permission`
  ADD CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`);

--
-- Filtros para la tabla `auth_user_groups`
--
ALTER TABLE `auth_user_groups`
  ADD CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  ADD CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);

--
-- Filtros para la tabla `auth_user_user_permissions`
--
ALTER TABLE `auth_user_user_permissions`
  ADD CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  ADD CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);

--
-- Filtros para la tabla `db_clientes`
--
ALTER TABLE `db_clientes`
  ADD CONSTRAINT `db_clientes_usuario_id_f52f8905_fk_auth_user_id` FOREIGN KEY (`usuario_id`) REFERENCES `auth_user` (`id`);

--
-- Filtros para la tabla `db_envios_fuera_de_linea`
--
ALTER TABLE `db_envios_fuera_de_linea`
  ADD CONSTRAINT `db_envios_fuera_de_linea_reviewed_by_id_2d2825d8_fk_auth_user_id` FOREIGN KEY (`reviewed_by_id`) REFERENCES `auth_user` (`id`);

--
-- Filtros para la tabla `db_mascotas`
--
ALTER TABLE `db_mascotas`
  ADD CONSTRAINT `db_mascotas_adoptado_por_id_2deaca3f_fk_db_clientes_id` FOREIGN KEY (`adoptado_por_id`) REFERENCES `db_clientes` (`id`);

--
-- Filtros para la tabla `db_solicitudes_adopcion`
--
ALTER TABLE `db_solicitudes_adopcion`
  ADD CONSTRAINT `db_solicitudes_adopcion_cliente_id_1a46c090_fk_db_clientes_id` FOREIGN KEY (`cliente_id`) REFERENCES `db_clientes` (`id`),
  ADD CONSTRAINT `db_solicitudes_adopcion_mascota_id_f58d5e2d_fk_db_mascotas_id` FOREIGN KEY (`mascota_id`) REFERENCES `db_mascotas` (`id`);

--
-- Filtros para la tabla `django_admin_log`
--
ALTER TABLE `django_admin_log`
  ADD CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  ADD CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
