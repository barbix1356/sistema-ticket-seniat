from locust import HttpUser, task, between

class FuncionarioSENIAT(HttpUser):
    # Simula el tiempo que tarda un usuario humano en leer la pantalla (entre 1 y 5 segundos)
    wait_time = between(1, 5)

    @task
    def intentar_entrar_al_sistema(self):
        # Simula a un usuario intentando entrar a la página principal
        self.client.get("/")

    @task
    def cargar_pantalla_login(self):
        # Simula a un usuario abriendo la página de login
        self.client.get("/accounts/login/")