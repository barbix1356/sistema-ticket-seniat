# 🎫 Sistema de Gestión de Tickets - Soporte SENIAT

Un sistema web robusto y responsivo desarrollado para gestionar las incidencias técnicas, reportes y requerimientos de soporte de la coordinación del SENIAT (Maturín). Este sistema optimiza el flujo de trabajo entre los funcionarios y el personal técnico.

## ✨ Características Principales

- **Gestión de Usuarios y Roles**: Diferentes niveles de acceso (Funcionario, Soporte Técnico, Supervisor, Administrador).
- **Flujo de Tickets**: Creación, asignación, seguimiento de estado (Abierto, En Proceso, Cerrado) y comentarios técnicos.
- **Inventario de Equipos**: Registro y control de los equipos informáticos asociados a la institución.
- **Panel de Control (Dashboard)**: Tarjetas informativas con estadísticas en tiempo real sobre los casos.
- **Sistema de Notificaciones**: Alertas dinámicas en pantalla al asignar o resolver tickets.
- **Perfil de Usuario**: Gestión de datos personales y actualización de contraseñas integrada.

## 🛠️ Tecnologías Utilizadas

- **Backend**: Python 3.x, Django 5.x
- **Frontend**: HTML5, CSS3, Bootstrap 5, Bootstrap Icons
- **Base de Datos**: SQLite (Desarrollo) / Configurable para PostgreSQL (Producción)
- **Servidor de Producción**: Waitress + Apache (Proxy Inverso)

## 🚀 Instalación en Entorno Local (Desarrollo)

Sigue estos pasos para correr el proyecto en tu computadora y realizar modificaciones:

1. **Clonar el repositorio**
   ```bash
   git clone [https://github.com/TU_USUARIO/sistema-ticket-seniat.git](https://github.com/TU_USUARIO/sistema-ticket-seniat.git)
   cd sistema-ticket-seniat
   Crear y activar el entorno virtual
2. Crear y activar el entorno virtual
python -m venv venv
# En Windows:
venv\Scripts\activate
Instalar las dependencias

3. Instalar las dependencias
pip install -r requirements.txt
Aplicar las migraciones (Base de datos)

4.Aplicar las migraciones (Base de datos)
python manage.py migrate
Crear un superusuario (Administrador)

5. Crear un superusuario (Administrador)
python manage.py createsuperuser
Ejecutar el servidor de desarrollo

6.Ejecutar el servidor de desarrollo
python manage.py runserver
