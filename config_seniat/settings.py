import os
from pathlib import Path
from dotenv import load_dotenv  # <--- Esto es lo nuevo

# Cargar las variables del archivo .env
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

# Lee la clave secreta desde el archivo .env (o usa una por defecto si falla)
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-clave-default-segura')

# Lee el modo debug del archivo .env (True/False)
DEBUG = os.getenv('DEBUG', 'True') == 'True'

# --- SEGURIDAD DE HOSTS ---
# Define qué dominios o IPs tienen permiso para servir esta aplicación.
# En un entorno local, por defecto permitimos localhost.
# Para producción, leemos la lista de dominios autorizados desde el archivo .env
# separándolos por comas (ej: "misistema.com,192.168.1.50").
allowed_hosts_env = os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1]')
ALLOWED_HOSTS = allowed_hosts_env.split(',')

INSTALLED_APPS = [
    'gestion_tickets',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config_seniat.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config_seniat.wsgi:application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

LANGUAGE_CODE = 'es-ve'
TIME_ZONE = 'America/Caracas'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

CSRF_TRUSTED_ORIGINS = ['http://localhost:8000', 'http://127.0.0.1:8000']
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

LOGIN_URL = 'login' 
LOGIN_REDIRECT_URL = 'lista_tickets'
LOGOUT_REDIRECT_URL = 'login'

# --- CONFIGURACIÓN DE CORREO  ---
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True


EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = f'Soporte SENIAT <{EMAIL_HOST_USER}>'