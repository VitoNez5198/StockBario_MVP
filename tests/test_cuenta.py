from uuid import uuid4

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.rate_limit import clear_rate_limits
from app.main import app


def test_registro_cuenta_locales_y_aislamiento_multilocal():
    clear_rate_limits()
    sufijo = uuid4().hex[:6]
    email = f"dueno_{sufijo}@test.cl"

    with TestClient(app) as client:
        assert client.get("/api/v1/cuenta/me").status_code == 401
        assert client.get("/api/v1/cuenta/locales").status_code == 401

        res_reg = client.post(
            "/api/v1/cuenta/registro",
            json={
                "nombre": "Don Tito",
                "email": email,
                "password": "clave-segura-123",
            },
        )
        assert res_reg.status_code == 201
        assert res_reg.json()["email"] == email

        assert (
            client.post(
                "/api/v1/cuenta/registro",
                json={
                    "nombre": "Otro",
                    "email": email,
                    "password": "otra-clave-123",
                },
            ).status_code
            == 409
        )

        assert client.get("/api/v1/cuenta/locales").json() == []

        res_a = client.post(
            "/api/v1/cuenta/locales",
            json={
                "nombre": f"Minimarket Norte {sufijo}",
                "direccion": "Av. Norte 123",
                "admin_nombre": "Admin Norte",
                "admin_pin": "4321",
            },
        )
        assert res_a.status_code == 201
        local_a = res_a.json()
        assert local_a["cantidad_usuarios"] == 1

        res_b = client.post(
            "/api/v1/cuenta/locales",
            json={
                "nombre": f"Minimarket Sur {sufijo}",
                "admin_nombre": "Admin Sur",
                "admin_pin": "9876",
            },
        )
        assert res_b.status_code == 201
        local_b = res_b.json()

        locales = client.get("/api/v1/cuenta/locales").json()
        assert len(locales) == 2

        res_sel = client.post(f"/api/v1/cuenta/locales/{local_a['id']}/seleccionar")
        assert res_sel.status_code == 200
        assert res_sel.json()["almacen_id"] == local_a["id"]

        usuarios_a = client.get("/api/v1/auth/usuarios").json()
        assert len(usuarios_a) == 1
        assert usuarios_a[0]["nombre"] == "Admin Norte"

        assert (
            client.post(
                "/api/v1/auth/login",
                json={"usuario_id": usuarios_a[0]["id"], "pin": "4321"},
            ).status_code
            == 200
        )
        res_prod = client.post(
            "/api/v1/inventario/productos",
            json={
                "nombre": f"Producto Exclusivo Norte {sufijo}",
                "unidad": "UN",
                "precio_costo": 500,
                "precio_venta": 900,
                "stock_actual": 10,
                "stock_minimo": 3,
            },
        )
        assert res_prod.status_code == 201

        assert (
            client.post(f"/api/v1/cuenta/locales/{local_b['id']}/seleccionar").status_code
            == 200
        )
        usuarios_b = client.get("/api/v1/auth/usuarios").json()
        assert len(usuarios_b) == 1
        assert usuarios_b[0]["nombre"] == "Admin Sur"
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"usuario_id": usuarios_b[0]["id"], "pin": "9876"},
            ).status_code
            == 200
        )
        prods_b = client.get("/api/v1/inventario/productos").json()
        assert prods_b == []

        assert client.post("/api/v1/cuenta/logout").status_code == 200
        assert client.get("/api/v1/cuenta/me").status_code == 401

        # 9. Rutas HTML: sin local vinculado /login redirige a /cuenta
        res_login_sin_local = client.get("/login", follow_redirects=False)
        assert res_login_sin_local.status_code == 302
        assert res_login_sin_local.headers["location"] == "/cuenta"

        res_cuenta_html = client.get("/cuenta")
        assert res_cuenta_html.status_code == 200
        assert "Crear cuenta" in res_cuenta_html.text

        # Iniciar sesion con la cuenta creada -> /locales carga y tras elegir local /login abre el PIN
        assert (
            client.post(
                "/api/v1/cuenta/login",
                json={"email": email, "password": "clave-segura-123"},
            ).status_code
            == 200
        )
        res_loc_html = client.get("/locales")
        assert res_loc_html.status_code == 200
        assert "Mis locales" in res_loc_html.text

        assert (
            client.post(f"/api/v1/cuenta/locales/{local_a['id']}/seleccionar").status_code
            == 200
        )
        res_pin_html = client.get("/login")
        assert res_pin_html.status_code == 200
        assert f"Minimarket Norte {sufijo}" in res_pin_html.text
        assert "Cambiar de local" in res_pin_html.text

        # 10. Landing publica en /inicio
        res_landing = client.get("/inicio")
        assert res_landing.status_code == 200
        assert "Plan Total Minimarket" in res_landing.text
        assert "$14.990" in res_landing.text


def test_rate_limit_registro_y_tope_locales():
    clear_rate_limits()
    settings = get_settings()
    ip_prueba = {"x-forwarded-for": "198.51.100.42"}

    try:
        with TestClient(app) as client:
            for i in range(settings.rate_limit_registro_max):
                res = client.post(
                    "/api/v1/cuenta/registro",
                    headers=ip_prueba,
                    json={
                        "nombre": f"Usuario {i}",
                        "email": f"rl_{i}_{uuid4().hex[:6]}@test.cl",
                        "password": "clave-segura-123",
                    },
                )
                assert res.status_code == 201

            res_bloqueado = client.post(
                "/api/v1/cuenta/registro",
                headers=ip_prueba,
                json={
                    "nombre": "Bot Extra",
                    "email": f"rl_extra_{uuid4().hex[:6]}@test.cl",
                    "password": "clave-segura-123",
                },
            )
            assert res_bloqueado.status_code == 429

            for j in range(settings.max_locales_por_cuenta):
                res_loc = client.post(
                    "/api/v1/cuenta/locales",
                    json={
                        "nombre": f"Local {j}",
                        "admin_nombre": f"Admin {j}",
                        "admin_pin": "1234",
                    },
                )
                assert res_loc.status_code == 201

            res_loc_extra = client.post(
                "/api/v1/cuenta/locales",
                json={
                    "nombre": "Local Extra",
                    "admin_nombre": "Admin Extra",
                    "admin_pin": "1234",
                },
            )
            assert res_loc_extra.status_code == 400
    finally:
        clear_rate_limits()
