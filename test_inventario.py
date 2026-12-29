# =============================================================
# TESTS
# =============================================================
# Para ejecutarlos:   python -m unittest
#
# Cada test usa una base de datos temporal, asi que nunca se
# modifica el archivo inventario.db del proyecto.

import contextlib
import io
import os
import tempfile
import unittest
from unittest.mock import patch

import conexion
import funciones
import funciones_sql as sql


class TestFuncionesSQL(unittest.TestCase):

    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        base_temporal = patch.object(conexion, "NOMBRE_DB", os.path.join(carpeta.name, "test.db"))
        base_temporal.start()
        self.addCleanup(base_temporal.stop)
        conexion.crear_tabla()

    def test_insertar_y_obtener_por_id(self):
        id_producto = sql.insertar_producto("yerba mate", "Paquete de 1 kg", 2, 6800, "almacen")

        self.assertEqual(sql.obtener_por_id(id_producto),
                         (id_producto, "yerba mate", "Paquete de 1 kg", 2, 6800.0, "almacen"))

    def test_obtener_por_id_inexistente(self):
        self.assertIsNone(sql.obtener_por_id(99))

    def test_actualizar(self):
        id_producto = sql.insertar_producto("manteca", "", 3, 4000, "lacteo")

        self.assertTrue(sql.actualizar_producto_db(id_producto, "manteca", "Pan de 200 g", 10, 4500, "lacteo"))
        self.assertEqual(sql.obtener_por_id(id_producto),
                         (id_producto, "manteca", "Pan de 200 g", 10, 4500.0, "lacteo"))

    def test_eliminar(self):
        id_producto = sql.insertar_producto("banana", "", 18, 1800, "fruta")

        self.assertTrue(sql.eliminar_producto_db(id_producto))
        self.assertEqual(sql.obtener_todos(), [])

    def test_buscar_por_parte_del_nombre(self):
        sql.insertar_producto("vino tinto", "", 10, 6500, "bebida")
        sql.insertar_producto("agua mineral", "", 40, 1300, "bebida")

        self.assertEqual([p[1] for p in sql.buscar_por_nombre("tint")], ["vino tinto"])

    def test_categorias_sin_repetir_y_ordenadas(self):
        sql.insertar_producto("manzana", "", 20, 2000, "fruta")
        sql.insertar_producto("banana", "", 18, 1800, "fruta")
        sql.insertar_producto("cerveza", "", 48, 1900, "bebida")

        self.assertEqual(sql.obtener_categorias(), ["bebida", "fruta"])

    def test_stock_bajo_incluye_el_limite_y_ordena_por_cantidad(self):
        sql.insertar_producto("arroz", "", 5, 2200, "almacen")
        sql.insertar_producto("sal fina", "", 0, 900, "almacen")
        sql.insertar_producto("azucar", "", 6, 1500, "almacen")

        self.assertEqual([p[1] for p in sql.obtener_bajo_limite(5)], ["sal fina", "arroz"])

    def test_error_al_insertar_no_guarda_nada(self):
        # El nombre es obligatorio en la tabla: SQLite rechaza el INSERT
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(sql.insertar_producto(None, "", 1, 100, "almacen"))

        self.assertEqual(sql.obtener_todos(), [])

    def test_texto_con_sql_se_guarda_como_texto(self):
        nombre = "x'); DROP TABLE productos;--"
        id_producto = sql.insertar_producto(nombre, "", 1, 100, "almacen")

        self.assertEqual(sql.obtener_por_id(id_producto)[1], nombre)


class TestValidaciones(unittest.TestCase):

    def responder(self, funcion, *respuestas, **opciones):
        # Simula lo que escribe la persona y oculta los mensajes de error
        with patch("builtins.input", side_effect=respuestas), contextlib.redirect_stdout(io.StringIO()):
            return funcion("", **opciones)

    def test_precio_acepta_coma_y_punto(self):
        self.assertEqual(self.responder(funciones.pedir_precio, "1500,50"), 1500.5)
        self.assertEqual(self.responder(funciones.pedir_precio, "1500.50"), 1500.5)

    def test_precio_rechaza_valores_invalidos(self):
        self.assertEqual(self.responder(funciones.pedir_precio, "abc", "0", "-5", "inf", "nan", "10"), 10)

    def test_entero_rechaza_negativos_y_texto(self):
        self.assertEqual(self.responder(funciones.pedir_entero, "-1", "dos", "3"), 3)

    def test_enter_conserva_el_valor_actual(self):
        self.assertEqual(self.responder(funciones.pedir_entero, "", actual=7), 7)
        self.assertEqual(self.responder(funciones.pedir_texto, "", actual="manteca"), "manteca")


if __name__ == "__main__":
    unittest.main()
