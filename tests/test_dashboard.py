from fastapi.testclient import TestClient

from app.main import app


def test_dashboard_resumen_api_y_vista_protegida():
    with TestClient(app) as client:
        res_anon = client.get("/", follow_redirects=False)
        assert res_anon.status_code == 302
        assert res_anon.headers["location"] == "/login"
        assert client.get("/api/v1/dashboard/resumen").status_code == 401

        usuarios = client.get("/api/v1/auth/usuarios").json()
        admin = next(u for u in usuarios if u["username"] == "admin")
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"usuario_id": admin["id"], "pin": "1234"},
            ).status_code
            == 200
        )

        res_html = client.get("/")
        assert res_html.status_code == 200
        assert "Resumen del dia" in res_html.text
        assert "Montos y Caja" in res_html.text
        assert "Inventario y Alertas" in res_html.text
        assert "Ultimas ventas de hoy" in res_html.text

        res_api = client.get("/api/v1/dashboard/resumen")
        assert res_api.status_code == 200
        data = res_api.json()
        assert isinstance(data["ventas_hoy_total"], int)
        assert isinstance(data["ventas_hoy_cantidad"], int)
        assert isinstance(data["efectivo_esperado"], int)
        assert isinstance(data["fiados_total"], int)
        assert isinstance(data["por_vencer"], int)
        assert isinstance(data["vencidos"], int)
        assert isinstance(data["stock_bajo"], int)
        assert isinstance(data["en_oferta"], int)
        assert isinstance(data["ultimas_ventas"], list)
        assert isinstance(data["alertas"], list)
