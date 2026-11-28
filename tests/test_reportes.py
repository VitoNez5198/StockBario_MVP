from fastapi.testclient import TestClient

from app.main import app


def test_reportes_permisos_resumen_y_exportacion_csv():
    with TestClient(app) as client:
        res_anon = client.get("/reportes", follow_redirects=False)
        assert res_anon.status_code == 302
        assert res_anon.headers["location"] == "/login"
        assert client.get("/api/v1/reportes/resumen").status_code == 401

        usuarios = client.get("/api/v1/auth/usuarios").json()
        admin = next(u for u in usuarios if u["username"] == "admin")
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"usuario_id": admin["id"], "pin": "1234"},
            ).status_code
            == 200
        )

        client.post(
            "/api/v1/auth/usuarios",
            json={
                "nombre": "Cajero Reporte",
                "username": "cajero_rep",
                "pin": "5678",
                "rol": "CAJERO",
            },
        )
        usuarios = client.get("/api/v1/auth/usuarios").json()
        cajero = next(u for u in usuarios if u["username"] == "cajero_rep")

        assert (
            client.post(
                "/api/v1/auth/login",
                json={"usuario_id": cajero["id"], "pin": "5678"},
            ).status_code
            == 200
        )
        res_caj_html = client.get("/reportes", follow_redirects=False)
        assert res_caj_html.status_code == 302
        assert res_caj_html.headers["location"] == "/"
        assert client.get("/api/v1/reportes/resumen").status_code == 403
        assert client.get("/api/v1/reportes/exportar.csv").status_code == 403

        assert (
            client.post(
                "/api/v1/auth/login",
                json={"usuario_id": admin["id"], "pin": "1234"},
            ).status_code
            == 200
        )
        res_html = client.get("/reportes")
        assert res_html.status_code == 200
        assert "Reportes Comerciales" in res_html.text
        assert "Exportar Excel" in res_html.text

        res_api = client.get("/api/v1/reportes/resumen")
        assert res_api.status_code == 200
        data = res_api.json()
        assert data["ventas_total"] >= 0
        assert data["ganancia_bruta"] == data["ventas_total"] - data["costo_vendido"]
        assert len(data["serie_diaria"]) == 7
        assert len(data["metodos_pago"]) == 4

        res_csv = client.get("/api/v1/reportes/exportar.csv")
        assert res_csv.status_code == 200
        assert "text/csv" in res_csv.headers["content-type"]
        assert "REPORTE COMERCIAL STOCKBARRIO" in res_csv.text

        res_xlsx = client.get("/api/v1/reportes/exportar.xlsx")
        assert res_xlsx.status_code == 200
        assert "spreadsheetml.sheet" in res_xlsx.headers["content-type"]
        assert res_xlsx.content[:2] == b"PK"
