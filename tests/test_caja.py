from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import update

from app.core.database import SessionLocal
from app.main import app
from app.models import EstadoCaja, SesionCaja


def _cerrar_cajas_abiertas() -> None:
    with SessionLocal() as db:
        db.execute(
            update(SesionCaja)
            .where(SesionCaja.estado == EstadoCaja.ABIERTA.value)
            .values(estado=EstadoCaja.CERRADA.value)
        )
        db.commit()


def test_flujo_caja_z_apertura_monitoreo_y_cierre():
    sufijo = uuid4().hex[:6]

    with TestClient(app) as client:
        _cerrar_cajas_abiertas()

        usuarios = client.get("/api/v1/auth/usuarios").json()
        admin = next(u for u in usuarios if u["username"] == "admin")
        assert client.post(
            "/api/v1/auth/login",
            json={"usuario_id": admin["id"], "pin": "1234"},
        ).status_code == 200

        # Preparar producto, cliente y cajero para el turno
        res_prod = client.post(
            "/api/v1/inventario/productos",
            json={
                "nombre": f"Producto Caja {sufijo}",
                "codigo_barras": f"785{sufijo}",
                "unidad": "UN",
                "precio_costo": 500,
                "precio_venta": 1000,
                "stock_actual": 20,
                "stock_minimo": 2,
            },
        )
        assert res_prod.status_code == 201
        prod_id = res_prod.json()["id"]

        res_cli = client.post(
            "/api/v1/fiados/clientes",
            json={"nombre": f"Cliente Caja {sufijo}", "limite_credito": 10000},
        )
        assert res_cli.status_code == 201
        cli_id = res_cli.json()["id"]

        client.post(
            "/api/v1/auth/usuarios",
            json={
                "nombre": "Cajero Caja",
                "username": "cajero_caja",
                "pin": "5678",
                "rol": "CAJERO",
            },
        )
        usuarios_adm = client.get("/api/v1/auth/usuarios/admin").json()
        cajero = next(u for u in usuarios_adm if u["username"] == "cajero_caja")
        assert (
            client.patch(
                f"/api/v1/auth/usuarios/{cajero['id']}",
                json={"pin": "5678", "rol": "CAJERO", "activo": True},
            ).status_code
            == 200
        )

        # Cambiar a CAJERO y verificar caja cerrada
        assert client.post(
            "/api/v1/auth/login",
            json={"usuario_id": cajero["id"], "pin": "5678"},
        ).status_code == 200

        estado_cerrado = client.get("/api/v1/caja/actual").json()
        assert estado_cerrado["abierta"] is False
        assert estado_cerrado["turno"] is None
        assert (
            client.post("/api/v1/caja/cerrar", json={"efectivo_contado": 0}).status_code == 400
        )

        # 1. Abrir turno con fondo inicial $15.000
        res_abrir = client.post("/api/v1/caja/abrir", json={"fondo_inicial": 15000})
        assert res_abrir.status_code == 201
        turno_id = res_abrir.json()["id"]

        # 2. Registrar ventas (EFECTIVO $2.000, DEBITO $3.000, FIADO $4.000) y abono EFECTIVO $1.500
        assert (
            client.post(
                "/api/v1/pos/ventas",
                json={
                    "metodo_pago": "EFECTIVO",
                    "monto_recibido": 2000,
                    "items": [{"producto_id": prod_id, "cantidad": 2}],
                },
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/v1/pos/ventas",
                json={
                    "metodo_pago": "DEBITO",
                    "items": [{"producto_id": prod_id, "cantidad": 3}],
                },
            ).status_code
            == 201
        )
        assert (
            client.post(
                "/api/v1/pos/ventas",
                json={
                    "metodo_pago": "FIADO",
                    "cliente_id": cli_id,
                    "items": [{"producto_id": prod_id, "cantidad": 4}],
                },
            ).status_code
            == 201
        )
        assert (
            client.post(
                f"/api/v1/fiados/clientes/{cli_id}/abonos",
                json={"monto": 1500, "metodo_pago": "EFECTIVO"},
            ).status_code
            == 201
        )

        # 3. Verificar monitoreo en vivo (esperado: 15.000 + 2.000 + 1.500 = 18.500; reales: 2.000 + 3.000 + 1.500 = 6.500)
        actual = client.get("/api/v1/caja/actual").json()
        assert actual["abierta"] is True
        turno = actual["turno"]
        assert turno["fondo_inicial"] == 15000
        assert turno["ventas_completadas"] == 3
        assert turno["total_ventas"] == 9000
        assert turno["ventas_por_metodo"]["efectivo"] == 2000
        assert turno["ventas_por_metodo"]["debito"] == 3000
        assert turno["ventas_por_metodo"]["fiado"] == 4000
        assert turno["abonos_por_metodo"]["efectivo"] == 1500
        assert turno["efectivo_esperado"] == 18500
        assert turno["total_ingresos_reales"] == 6500

        # 4. Cerrar turno con $18.000 contados -> diferencia -500
        res_cierre = client.post("/api/v1/caja/cerrar", json={"efectivo_contado": 18000})
        assert res_cierre.status_code == 200
        cerrado = res_cierre.json()
        assert cerrado["estado"] == "CERRADA"
        assert cerrado["efectivo_contado"] == 18000
        assert cerrado["diferencia"] == -500

        assert client.get("/api/v1/caja/actual").json()["abierta"] is False
        historial = client.get("/api/v1/caja/historial").json()
        assert any(h["id"] == turno_id and h["diferencia"] == -500 for h in historial)


def test_vista_html_caja_protegida():
    with TestClient(app) as client:
        res_anon = client.get("/caja", follow_redirects=False)
        assert res_anon.status_code == 302
        assert res_anon.headers["location"] == "/login"

        usuarios = client.get("/api/v1/auth/usuarios").json()
        admin = next(u for u in usuarios if u["username"] == "admin")
        assert client.post(
            "/api/v1/auth/login",
            json={"usuario_id": admin["id"], "pin": "1234"},
        ).status_code == 200
        res = client.get("/caja")
        assert res.status_code == 200
        assert "Caja y Arqueo Z" in res.text
