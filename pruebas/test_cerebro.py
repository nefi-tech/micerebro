"""Pruebas de lo que el kit promete: que nada de lo tuyo se pierde ni se pisa.

    uv run python -m unittest discover pruebas

No usan IA ni internet: trabajan con carpetas temporales.
"""

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cerebro.almacen import Carpeta
from cerebro.cli import copiar
from cerebro.config import Config
from cerebro.notas import DEL_BUCKET, ENTRADA, INDICE, REGISTRO
from cerebro.ordenar import anotar, guardar_entrada, pendientes
from cerebro.preguntar import _lo_que_toca

SIN_IA = Config(ia="ninguna")
AHORA = datetime(2026, 11, 28, 10, 0, 0)


def carpeta() -> Carpeta:
    return Carpeta(tempfile.mkdtemp())


class LaEntrada(unittest.TestCase):
    def test_se_guarda_sin_quitarle_nada(self):
        almacen = carpeta()
        texto = "  \n  Le presté 100 soles a Marco.  \n\n   Me paga el viernes.\n\n"
        anotar(SIN_IA, almacen, texto)
        (clave,) = almacen.listar(f"{ENTRADA}/")
        guardado = (almacen.raiz / clave).read_bytes().decode("utf-8")
        self.assertTrue(guardado.endswith("---\n\n" + texto))

    def test_dos_capturas_iguales_en_el_mismo_segundo_no_se_pisan(self):
        almacen = carpeta()
        comun = "Tengo que acordarme de llamar a la profesora de "
        primera = guardar_entrada(almacen, comun + "Cálculo.", "texto", AHORA)
        segunda = guardar_entrada(almacen, comun + "Física.", "texto", AHORA)
        self.assertNotEqual(primera, segunda)
        self.assertIn("Cálculo.", almacen.leer(primera))
        self.assertIn("Física.", almacen.leer(segunda))

    def test_un_texto_vacio_no_guarda_nada(self):
        almacen = carpeta()
        self.assertEqual(anotar(SIN_IA, almacen, "   \n "), [])
        self.assertEqual(almacen.listar(), [])


class Copiar(unittest.TestCase):
    """`subir` y `bajar` usan la misma función: aquí los dos lados son carpetas."""

    def test_copia_lo_que_falta(self):
        bucket, laptop = carpeta(), carpeta()
        bucket.escribir("10-Estudio/nota.md", "del bucket")
        copiadas, choques = copiar(bucket, laptop, DEL_BUCKET)
        self.assertEqual((copiadas, choques), (1, []))
        self.assertEqual(laptop.leer("10-Estudio/nota.md"), "del bucket")

    def test_no_pisa_lo_que_cambiaste_en_la_laptop(self):
        bucket, laptop = carpeta(), carpeta()
        bucket.escribir("10-Estudio/nota.md", "versión vieja del bucket")
        laptop.escribir("10-Estudio/nota.md", "mi edición de hoy")
        copiadas, choques = copiar(bucket, laptop, DEL_BUCKET)
        self.assertEqual(choques, ["10-Estudio/nota.md"])
        self.assertEqual(laptop.leer("10-Estudio/nota.md"), "mi edición de hoy")
        self.assertEqual(laptop.leer(f"10-Estudio/nota{DEL_BUCKET}.md"), "versión vieja del bucket")

    def test_repetir_la_copia_no_multiplica_los_choques(self):
        bucket, laptop = carpeta(), carpeta()
        bucket.escribir("nota.md", "una")
        laptop.escribir("nota.md", "otra")
        copiar(bucket, laptop, DEL_BUCKET)
        copiar(bucket, laptop, DEL_BUCKET)
        notas = [clave for clave in laptop.listar() if clave != INDICE]
        self.assertEqual(notas, [f"nota{DEL_BUCKET}.md", "nota.md"])

    def test_el_registro_se_une_y_no_pierde_lineas(self):
        bucket, laptop = carpeta(), carpeta()
        bucket.escribir(REGISTRO, "# Registro\n\n- entró A\n- entró B\n")
        laptop.escribir(REGISTRO, "# Registro\n\n- entró A\n- entró C\n")
        _, choques = copiar(bucket, laptop, DEL_BUCKET)
        self.assertEqual(choques, [])
        registro = laptop.leer(REGISTRO)
        for linea in ("- entró A", "- entró B", "- entró C"):
            self.assertEqual(registro.count(linea), 1)

    def test_la_copia_de_un_choque_no_queda_como_entrada_por_ordenar(self):
        almacen = carpeta()
        almacen.escribir(f"{ENTRADA}/2026-11-28 100000 algo{DEL_BUCKET}.md", "x")
        self.assertEqual(pendientes(almacen), [])


class LoQueLeeElModelo(unittest.TestCase):
    def test_una_nota_corta_viaja_entera(self):
        self.assertEqual(_lo_que_toca("Marco me debe 100 soles.", {"marco"}), "Marco me debe 100 soles.")

    def test_de_una_nota_larga_viaja_el_dato_aunque_este_al_final(self):
        relleno = "Hoy hablamos de muchas cosas en la reunión del equipo. " * 60
        texto = relleno + "El examen final de Cálculo es el 16 de diciembre."
        recorte = _lo_que_toca(texto, {"examen", "calcul"})
        self.assertIn("16 de diciembre", recorte)
        self.assertLessEqual(len(recorte), 1700)


if __name__ == "__main__":
    unittest.main()
