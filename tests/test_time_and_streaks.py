"""Zonas horarias y cálculo de racha. Lógica pura, sin base de datos."""

from datetime import date, datetime, timezone

from app.core.time import day_bounds, day_bounds_for_date, local_date
from app.services.stats_service import _streaks

MADRID = "Europe/Madrid"


def test_el_dia_del_usuario_no_es_el_dia_utc():
    """23:30 en Madrid (invierno, UTC+1) sigue siendo 22:30 UTC del mismo día."""
    moment = datetime(2026, 1, 15, 22, 30, tzinfo=timezone.utc)
    assert local_date(moment, MADRID) == date(2026, 1, 15)

    # Pero 23:30 UTC ya es el día 16 en Madrid.
    assert local_date(datetime(2026, 1, 15, 23, 30, tzinfo=timezone.utc), MADRID) == date(2026, 1, 16)


def test_day_bounds_cubre_24_horas():
    start, end = day_bounds_for_date(date(2026, 1, 15), MADRID)
    assert start == datetime(2026, 1, 14, 23, 0, tzinfo=timezone.utc)
    assert end == datetime(2026, 1, 15, 23, 0, tzinfo=timezone.utc)


def test_day_bounds_respeta_el_horario_de_verano():
    """En julio Madrid es UTC+2, así que el día empieza una hora antes en UTC."""
    start, _ = day_bounds_for_date(date(2026, 7, 15), MADRID)
    assert start == datetime(2026, 7, 14, 22, 0, tzinfo=timezone.utc)


def test_zona_horaria_invalida_cae_a_utc():
    start, _ = day_bounds_for_date(date(2026, 1, 15), "Marte/Olympus")
    assert start == datetime(2026, 1, 15, 0, 0, tzinfo=timezone.utc)


def test_day_bounds_usa_el_dia_local_del_momento():
    moment = datetime(2026, 1, 15, 23, 30, tzinfo=timezone.utc)  # 16 de enero en Madrid
    start, end = day_bounds(moment, MADRID)
    assert start == datetime(2026, 1, 15, 23, 0, tzinfo=timezone.utc)
    assert end == datetime(2026, 1, 16, 23, 0, tzinfo=timezone.utc)


# --------------------------------------------------------------------------- #
# Racha
# --------------------------------------------------------------------------- #

TODAY = date(2026, 1, 15)


def test_sin_actividad_no_hay_racha():
    assert _streaks(set(), TODAY) == (0, 0)


def test_racha_de_dias_consecutivos_hasta_hoy():
    days = {date(2026, 1, 13), date(2026, 1, 14), TODAY}
    assert _streaks(days, TODAY) == (3, 3)


def test_la_racha_no_se_rompe_si_hoy_aun_no_has_estudiado():
    """A media mañana, sin repasos todavía, la racha de ayer sigue viva."""
    days = {date(2026, 1, 13), date(2026, 1, 14)}
    assert _streaks(days, TODAY) == (2, 2)


def test_un_hueco_corta_la_racha_actual_pero_no_la_maxima():
    days = {
        date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3), date(2026, 1, 4),  # racha de 4
        date(2026, 1, 14), TODAY,                                               # racha actual de 2
    }
    current, longest = _streaks(days, TODAY)
    assert current == 2
    assert longest == 4


def test_actividad_antigua_sin_continuidad_no_cuenta_como_racha_actual():
    days = {date(2025, 12, 1), date(2025, 12, 2)}
    assert _streaks(days, TODAY) == (0, 2)
