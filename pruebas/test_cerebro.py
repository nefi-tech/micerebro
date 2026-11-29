"""Pruebas de lo que el kit promete: que nada de lo tuyo se pierde ni se pisa.

    uv run python -m unittest discover pruebas

No usan IA ni internet: trabajan con carpetas temporales.
"""

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from unittest import mock

from cerebro import crear, ia
from cerebro.almacen import Carpeta
from cerebro.cli import copiar
from cerebro.config import Config
from cerebro.notas import DEL_BUCKET, ENTRADA, INDICE, REGISTRO, es_copia, es_nota
from cerebro.ordenar import anotar, guardar_entrada, pendientes
from cerebro.preguntar import _lo_que_toca

SIN_IA = Config(ia="ninguna")
CON_IA = Config(ia="ollama")
AHORA = datetime(2026, 11, 28, 10, 0, 0)


def carpeta() -> Carpeta:
    return Carpeta(tempfile.mkdtemp())


def cerebro_armado() -> Carpeta:
    almacen = carpeta()
    crear.crear(almacen, {"persona": {"nombre": "Ana"}, "dominios": [{"nombre": "Estudio", "intereses": [{"nombre": "Tesis"}]}]})
    return almacen


def modelo_que_responde(config, sistema, mensaje, json=False):
    """Hace de modelo: una sola nota con todo el texto, en la primera carpeta."""
    return '{"notas": [{"titulo": "Avance de la tesis", "desde": 1, "hasta": 1, "carpeta": 1, "tags": ["tesis"]}]}'


def modelo_caido(config, sistema, mensaje, json=False):
    raise ia.ErrorDeIA("Ollama no está corriendo.")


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

    def test_diez_capturas_iguales_a_la_vez_son_diez_entradas(self):
        almacen = carpeta()
        with ThreadPoolExecutor(max_workers=10) as hilos:
            claves = list(hilos.map(lambda _: guardar_entrada(almacen, "La misma frase.", "texto", AHORA), range(10)))
        self.assertEqual(len(set(claves)), 10)
        self.assertEqual(len(almacen.listar(f"{ENTRADA}/")), 10)

    def test_un_texto_vacio_no_guarda_nada(self):
        almacen = carpeta()
        self.assertEqual(anotar(SIN_IA, almacen, "   \n "), [])
        self.assertEqual(almacen.listar(), [])


class Ordenar(unittest.TestCase):
    """Con un modelo de mentira, para no depender de Ollama."""

    def test_diez_notas_iguales_a_la_vez_no_se_pisan_y_el_registro_las_tiene_todas(self):
        almacen = cerebro_armado()
        with mock.patch.object(ia, "preguntar", modelo_que_responde):
            with ThreadPoolExecutor(max_workers=10) as hilos:
                list(hilos.map(lambda _: anotar(CON_IA, almacen, "Terminé el capítulo dos."), range(10)))
        self.assertEqual(sum(1 for clave in almacen.listar() if es_nota(clave)), 10)
        self.assertEqual(almacen.leer(REGISTRO).count("| texto |"), 10)
        self.assertEqual(pendientes(almacen), [])

    def test_si_la_ia_no_responde_la_entrada_queda_pendiente(self):
        almacen = cerebro_armado()
        with mock.patch.object(ia, "preguntar", modelo_caido):
            with self.assertRaises(ia.ErrorDeIA):
                anotar(CON_IA, almacen, "Terminé el capítulo dos.")
        self.assertEqual(len(pendientes(almacen)), 1)
        self.assertEqual(sum(1 for clave in almacen.listar() if es_nota(clave)), 0)


class LaCarpeta(unittest.TestCase):
    def test_una_clave_no_puede_salir_de_la_carpeta(self):
        almacen = carpeta()
        for clave in ("../fuera.md", "10-Estudio/../../fuera.md", "/etc/fuera.md", "C:/fuera.md", ""):
            with self.assertRaises(ValueError):
                almacen.escribir(clave, "x")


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
        (copia,) = [clave for clave in laptop.listar() if es_copia(clave)]
        self.assertIn(DEL_BUCKET, copia)
        self.assertEqual(laptop.leer(copia), "versión vieja del bucket")

    def test_repetir_la_copia_no_multiplica_los_choques(self):
        bucket, laptop = carpeta(), carpeta()
        bucket.escribir("nota.md", "una")
        laptop.escribir("nota.md", "otra")
        copiar(bucket, laptop, DEL_BUCKET)
        copiar(bucket, laptop, DEL_BUCKET)
        self.assertEqual(len([clave for clave in laptop.listar() if clave != INDICE]), 2)

    def test_dos_versiones_distintas_del_bucket_dejan_dos_copias(self):
        bucket, laptop = carpeta(), carpeta()
        laptop.escribir("nota.md", "la mía")
        bucket.escribir("nota.md", "primera del bucket")
        copiar(bucket, laptop, DEL_BUCKET)
        bucket.escribir("nota.md", "segunda del bucket")
        copiar(bucket, laptop, DEL_BUCKET)
        copias = sorted(laptop.leer(clave) for clave in laptop.listar() if es_copia(clave))
        self.assertEqual(copias, ["primera del bucket", "segunda del bucket"])
        self.assertEqual(laptop.leer("nota.md"), "la mía")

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
        almacen.escribir(f"{ENTRADA}/2026-11-28 100000 algo ({DEL_BUCKET} 3fa9c1).md", "x")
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

    def test_tambien_si_la_nota_es_un_solo_parrafo_sin_puntos(self):
        texto = "y después hablamos de otra cosa " * 80 + "y el examen de Cálculo quedó para el 16 de diciembre"
        self.assertIn("16 de diciembre", _lo_que_toca(texto, {"examen", "calcul"}))


if __name__ == "__main__":
    unittest.main()
