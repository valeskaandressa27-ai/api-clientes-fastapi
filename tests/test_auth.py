"""Testes do fluxo de autenticação administrativa."""

def test_endpoints_de_dados_exigem_sessao(unauthenticated_client):
    assert unauthenticated_client.get("/api/clientes").status_code == 401
    assert unauthenticated_client.get("/api/dashboard/resumo").status_code == 401


def test_login_com_credenciais_invalidas(unauthenticated_client):
    resposta = unauthenticated_client.post(
        "/api/auth/login",
        json={"username": "usuario.errado@example.com", "password": "senha-errada"},
    )
    assert resposta.status_code == 401
    assert "cm_admin_session" not in resposta.cookies


def test_login_valido_emite_cookie_http_only(unauthenticated_client):
    resposta = unauthenticated_client.post(
        "/api/auth/login",
        json={"username": "admin@example.com", "password": "test-password-for-ci-only"},
    )
    assert resposta.status_code == 200
    set_cookie = resposta.headers["set-cookie"].lower()
    assert "httponly" in set_cookie
    assert "samesite=strict" in set_cookie
    assert unauthenticated_client.get("/api/auth/me").json()["authenticated"] is True


def test_logout_invalida_cookie(client):
    resposta = client.post("/api/auth/logout")
    assert resposta.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_health_check_permanece_publico(unauthenticated_client):
    resposta = unauthenticated_client.get("/health")
    assert resposta.status_code == 200


def test_cadastro_publico_cria_empresa_e_administrador(unauthenticated_client):
    resposta = unauthenticated_client.post("/api/auth/register", json={
        "empresa": "Empresa Exemplo", "nome": "Ana Silva",
        "email": "ana@empresa-exemplo.com", "senha": "senha-forte-123",
    })
    assert resposta.status_code == 201
    login = unauthenticated_client.post("/api/auth/login", json={
        "username": "ana@empresa-exemplo.com", "password": "senha-forte-123",
    })
    assert login.status_code == 200
    sessao = unauthenticated_client.get("/api/auth/me").json()
    assert sessao["role"] == "admin"
    assert isinstance(sessao["empresa_id"], int)


def test_cadastro_publico_rejeita_email_duplicado(unauthenticated_client):
    payload = {"empresa": "Empresa A", "nome": "Ana Silva",
               "email": "ana@duplicado.com", "senha": "senha-forte-123"}
    assert unauthenticated_client.post("/api/auth/register", json=payload).status_code == 201
    payload["empresa"] = "Empresa B"
    assert unauthenticated_client.post("/api/auth/register", json=payload).status_code == 409


def test_dados_de_clientes_isolados_entre_empresas(unauthenticated_client):
    cadastro_a = {"empresa": "Empresa A", "nome": "Ana", "email": "ana@tenant-a.com", "senha": "senha-forte-123"}
    cadastro_b = {"empresa": "Empresa B", "nome": "Bia", "email": "bia@tenant-b.com", "senha": "senha-forte-123"}
    assert unauthenticated_client.post("/api/auth/register", json=cadastro_a).status_code == 201
    assert unauthenticated_client.post("/api/auth/login", json={"username": cadastro_a["email"], "password": cadastro_a["senha"]}).status_code == 200
    cliente = {"nome": "Cliente A", "email": "cliente@exemplo.com", "telefone": "81999998888", "cpf": "52998224725"}
    criado = unauthenticated_client.post("/api/clientes", json=cliente)
    assert criado.status_code == 201
    cliente_id = criado.json()["id"]
    unauthenticated_client.post("/api/auth/logout")
    assert unauthenticated_client.post("/api/auth/register", json=cadastro_b).status_code == 201
    assert unauthenticated_client.post("/api/auth/login", json={"username": cadastro_b["email"], "password": cadastro_b["senha"]}).status_code == 200
    assert unauthenticated_client.get("/api/clientes").json()["total"] == 0
    assert unauthenticated_client.get(f"/api/clientes/{cliente_id}").status_code == 404
