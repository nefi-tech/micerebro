"""Pruebas de lo que el kit promete: que nada de lo tuyo se pierde ni se pisa.

    uv run python -m unittest discover pruebas

No usan IA ni internet: el modelo se reemplaza por uno de mentira que responde
lo que cada prueba necesita, también que está apagado o que dice cualquier cosa.
"""

import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from unittest import mock

from cerebro import crear, ia
from cerebro.almacen import Carpeta
from cerebro.config import Config
from cerebro.notas import BANDEJA, ENTRADA, REGISTRO, es_nota
from cerebro.ordenar import anotar, guardar_entrada, ordenar_pendientes, pendientes
from cerebro.preguntar import _lo_que_toca
from cerebro.servidor import Cerebro

AHORA = datetime(2026, 11, 28, 10, 0, 0)
ESTRUCTURA = {"persona": {"nombre": "Ana"}, "dominios": [{"nombre": "Estudio", "intereses": [{"nombre": "Tesis"}]}]}
UNA_NOTA = '{"notas": [{"titulo": "Avance de la tesis", "desde": 1, "hasta": 99, "carpeta": 1, "tags": ["tesis"]}]}'
LARGO = "\n\n".join(f"Párrafo {i}: hoy avancé con la parte {i} de la tesis." for i in range(1, 15))  # 3 tandas


def carpeta() -> Carpeta:
    return Carpeta(tempfile.mkdtemp())


def modelo_bueno(config, sistema, mensaje, json=False):
    return UNA_NOTA


def modelo_caido(config, sistema, mensaje, json=False):
    raise ia.ErrorDeIA("Ollama no está corriendo.")


def modelo_que_delira(config, sistema, mensaje, json=False):
    return "Claro, con gusto te ayudo a ordenar tus notas."


def modelo(*respuestas):
    """Un modelo que responde eso, en ese orden, y después siempre bien."""
    cola = list(respuestas)
    candado = threading.Lock()

    def responder(config, sistema, mensaje, json=False):
        with candado:
            actual = cola.pop(0) if cola else modelo_bueno
        return actual(config, sistema, mensaje, json)

    return responder


def con(responde):
    return mock.patch.object(ia, "preguntar", responde)


CON_IA, SIN_IA = Config(ia="ollama"), Config(ia="ninguna")


def notas_de(almacen) -> list[str]:
    return [clave for clave in almacen.listar() if es_nota(clave)]


def entradas_de(almacen) -> list[str]:
    return [clave for clave in almacen.listar(f"{ENTRADA}/") if clave.count("/") == 1]


# --- Lo que tiene que cumplir cualquier almacén ------------------------------


class Comun:
    """Las reglas. La carpeta las hereda más abajo."""

    def nuevo(self):
        raise NotImplementedError

    def armado(self):
        almacen = self.nuevo()
        crear.crear(almacen, ESTRUCTURA)
        return almacen

    # crear y añadir

    def test_crear_no_pisa(self):
        almacen = self.nuevo()
        self.assertTrue(almacen.crear("nota.md", "la primera"))
        self.assertFalse(almacen.crear("nota.md", "la segunda"))
        self.assertEqual(almacen.leer("nota.md"), "la primera")

    def test_de_diez_que_crean_lo_mismo_a_la_vez_gana_uno(self):
        almacen = self.nuevo()
        with ThreadPoolExecutor(10) as hilos:
            ganaron = list(hilos.map(lambda i: almacen.crear("nota.md", f"soy {i}"), range(10)))
        self.assertEqual(sum(ganaron), 1)

    def test_diez_que_anaden_a_la_vez_dejan_diez_lineas(self):
        almacen = self.nuevo()
        with ThreadPoolExecutor(10) as hilos:
            list(hilos.map(lambda i: almacen.anadir(REGISTRO, f"- línea {i}\n"), range(10)))
        self.assertEqual(almacen.leer(REGISTRO).count("- línea"), 10)

    # la entrada

    def test_la_entrada_se_guarda_sin_quitarle_nada(self):
        almacen = self.nuevo()
        texto = "  \n  Le presté 100 soles a Marco.  \n\n   Me paga el viernes.\n\n"
        anotar(SIN_IA, almacen, texto)
        (clave,) = entradas_de(almacen)
        self.assertTrue(almacen.leer(clave).endswith("---\n\n" + texto))

    def test_dos_capturas_que_empiezan_igual_en_el_mismo_segundo_no_se_pisan(self):
        almacen = self.nuevo()
        comun = "Tengo que acordarme de llamar a la profesora de "
        primera = guardar_entrada(almacen, comun + "Cálculo.", "texto", AHORA)
        segunda = guardar_entrada(almacen, comun + "Física.", "texto", AHORA)
        self.assertNotEqual(primera, segunda)
        self.assertIn("Cálculo.", almacen.leer(primera))
        self.assertIn("Física.", almacen.leer(segunda))

    def test_diez_capturas_iguales_a_la_vez_son_diez_entradas(self):
        almacen = self.nuevo()
        with ThreadPoolExecutor(10) as hilos:
            claves = list(hilos.map(lambda _: guardar_entrada(almacen, "La misma frase.", "texto", AHORA), range(10)))
        self.assertEqual(len(set(claves)), 10)
        self.assertEqual(len(entradas_de(almacen)), 10)

    def test_un_texto_vacio_no_guarda_nada(self):
        almacen = self.nuevo()
        self.assertEqual(anotar(SIN_IA, almacen, "   \n "), [])
        self.assertEqual(almacen.listar(), [])

    # ordenar

    def test_diez_notas_iguales_a_la_vez_no_se_pisan_y_el_registro_las_tiene_todas(self):
        almacen = self.armado()
        with con(modelo_bueno), ThreadPoolExecutor(10) as hilos:
            list(hilos.map(lambda _: anotar(CON_IA, almacen, "Terminé el capítulo dos."), range(10)))
        self.assertEqual(len(notas_de(almacen)), 10)
        self.assertEqual(almacen.leer(REGISTRO).count("| texto |"), 10)
        self.assertEqual(pendientes(almacen), [])

    def test_si_no_hay_modelo_la_entrada_queda_pendiente_y_despues_se_retoma(self):
        almacen = self.armado()
        with con(modelo_caido), self.assertRaises(ia.ErrorDeIA):
            anotar(CON_IA, almacen, "Terminé el capítulo dos.")
        self.assertEqual((len(pendientes(almacen)), len(notas_de(almacen))), (1, 0))
        with con(modelo_bueno):
            ordenar_pendientes(CON_IA, almacen)
        self.assertEqual((len(pendientes(almacen)), len(notas_de(almacen))), (0, 1))

    def test_si_el_modelo_delira_el_texto_va_a_la_bandeja_y_no_queda_pendiente(self):
        almacen = self.armado()
        with con(modelo_que_delira):
            (nota,) = anotar(CON_IA, almacen, "Terminé el capítulo dos.")
        self.assertEqual(nota.carpeta, BANDEJA)
        self.assertIn("Terminé el capítulo dos.", almacen.leer(nota.clave))
        self.assertEqual(pendientes(almacen), [])

    def test_si_el_modelo_delira_una_vez_se_le_pregunta_otra(self):
        almacen = self.armado()
        with con(modelo(modelo_que_delira)):
            (nota,) = anotar(CON_IA, almacen, "Terminé el capítulo dos.")
        self.assertNotEqual(nota.carpeta, BANDEJA)

    def test_una_entrada_que_el_modelo_no_entiende_no_frena_a_las_demas(self):
        almacen = self.armado()
        for texto in ("Primera.", "Segunda.", "Tercera."):
            anotar(SIN_IA, almacen, texto)
        with con(modelo(modelo_que_delira, modelo_que_delira)):  # falla dos veces con la primera
            hechas, error = ordenar_pendientes(CON_IA, almacen)
        self.assertEqual((len(hechas), error, pendientes(almacen)), (3, "", []))

    def test_ordenar_dos_veces_no_duplica_notas(self):
        almacen = self.armado()
        anotar(SIN_IA, almacen, "Terminé el capítulo dos.")
        with con(modelo_bueno):
            ordenar_pendientes(CON_IA, almacen)
            ordenar_pendientes(CON_IA, almacen)
        self.assertEqual(len(notas_de(almacen)), 1)

    # textos largos

    def test_un_texto_largo_deja_su_copia_exacta_y_una_entrada_por_tanda(self):
        almacen = self.armado()
        with con(modelo_bueno):
            notas = anotar(CON_IA, almacen, LARGO)
        (copia,) = almacen.listar(f"{ENTRADA}/archivos/")
        self.assertEqual(almacen.leer(copia), LARGO)
        self.assertEqual((len(entradas_de(almacen)), len(notas), pendientes(almacen)), (3, 3, []))

    def test_dos_textos_largos_en_el_mismo_segundo_dejan_dos_copias_exactas(self):
        almacen = self.armado()
        with mock.patch("cerebro.ordenar.datetime") as reloj:
            reloj.now.return_value = AHORA
            anotar(SIN_IA, almacen, LARGO)
            anotar(SIN_IA, almacen, LARGO.replace("tesis", "práctica"))
        copias = sorted(almacen.leer(clave) for clave in almacen.listar(f"{ENTRADA}/archivos/"))
        self.assertEqual(copias, sorted([LARGO, LARGO.replace("tesis", "práctica")]))

    def test_si_el_modelo_se_cae_a_mitad_de_un_texto_largo_lo_que_falta_se_retoma(self):
        almacen = self.armado()
        with con(modelo(modelo_bueno, modelo_caido)), self.assertRaises(ia.ErrorDeIA):
            anotar(CON_IA, almacen, LARGO)
        self.assertEqual((len(notas_de(almacen)), len(pendientes(almacen))), (1, 2))
        with con(modelo_bueno):
            ordenar_pendientes(CON_IA, almacen)
        self.assertEqual((len(notas_de(almacen)), len(pendientes(almacen))), (3, 0))

    def test_un_audio_largo_sin_parrafos_tambien_se_parte(self):
        almacen = self.armado()
        dictado = " ".join(f"Y después hablamos del punto {i} de la reunión." for i in range(200))
        anotar(SIN_IA, almacen, dictado, medio="voz")
        self.assertGreater(len(entradas_de(almacen)), 1)
        (copia,) = almacen.listar(f"{ENTRADA}/archivos/")
        self.assertEqual(almacen.leer(copia), dictado)

    # la página se porta como la terminal

    def test_la_pagina_sin_modelo_guarda_y_avisa_igual_que_la_terminal(self):
        almacen = self.armado()
        pagina = Cerebro.__new__(Cerebro)  # sin abrir una carpeta: se le pone el almacén de la prueba
        pagina.almacen, pagina.con_ia, pagina.sin_ia, pagina.hay_ia = almacen, CON_IA, SIN_IA, True
        with con(modelo_caido):
            respuesta = pagina.nota({"texto": "Terminé el capítulo dos.", "con_ia": True})
        self.assertEqual((respuesta["notas"], respuesta["ordenado"]), ([], False))
        self.assertIn("quedó guardado", respuesta["aviso"])
        self.assertEqual(len(pendientes(almacen)), 1)


class EnCarpeta(Comun, unittest.TestCase):
    def nuevo(self):
        return carpeta()

    def test_una_clave_no_puede_salir_de_la_carpeta(self):
        almacen = carpeta()
        for clave in ("../fuera.md", "10-Estudio/../../fuera.md", "/etc/fuera.md", "C:/fuera.md", ""):
            with self.assertRaises(ValueError):
                almacen.escribir(clave, "x")


class LoQueLeeElModelo(unittest.TestCase):
    def test_una_nota_corta_viaja_entera(self):
        self.assertEqual(_lo_que_toca("Marco me debe 100 soles.", {"marco"}), "Marco me debe 100 soles.")

    def test_de_una_nota_larga_viaja_el_dato_aunque_este_al_final(self):
        relleno = "Hoy hablamos de muchas cosas en la reunión del equipo. " * 60
        recorte = _lo_que_toca(relleno + "El examen final de Cálculo es el 16 de diciembre.", {"examen", "calcul"})
        self.assertIn("16 de diciembre", recorte)
        self.assertLessEqual(len(recorte), 1700)

    def test_tambien_si_la_nota_es_un_solo_parrafo_sin_puntos(self):
        texto = "y después hablamos de otra cosa " * 80 + "y el examen de Cálculo quedó para el 16 de diciembre"
        self.assertIn("16 de diciembre", _lo_que_toca(texto, {"examen", "calcul"}))


if __name__ == "__main__":
    unittest.main()
