"""Tester för full-till-full-förbrukning, inkl. partiella och missade tankningar."""

from app.models import Fillup
from app.services.stats import _avg_consumption, _consumption_per_fillup


def _f(fid, odo, qty, *, full=True, missed=False) -> Fillup:
    return Fillup(
        id=fid,
        vehicle_id=1,
        user_id=1,
        fuel_quantity=qty,
        per_unit_price=0,
        total_amount=0,
        odo_reading=odo,
        is_tank_full=full,
        has_missed_fillup=missed,
    )


def test_enkelt_intervall():
    # 1000 (full, baseline) -> 1500 (full, 35L) => 35/500*100 = 7.0
    fillups = [_f(1, 1000, 40), _f(2, 1500, 35)]
    cons = _consumption_per_fillup(fillups)
    assert 1 not in cons  # baseline får ingen förbrukning
    assert round(cons[2], 2) == 7.0
    assert round(_avg_consumption(fillups), 2) == 7.0


def test_partiell_tankning_summeras_in_i_intervallet():
    # 1000 (full) -> 1300 (partiell, 20L) -> 1500 (full, 15L)
    # Intervallet 1000->1500: bränsle = 20+15 = 35 över 500 => 7.0
    fillups = [_f(1, 1000, 40), _f(2, 1300, 20, full=False), _f(3, 1500, 15)]
    cons = _consumption_per_fillup(fillups)
    assert 2 not in cons  # partiell tankning avslutar inget intervall
    assert round(cons[3], 2) == 7.0
    assert round(_avg_consumption(fillups), 2) == 7.0


def test_missad_tankning_ogiltigforklarar_intervallet():
    # 1000 (full) -> 1500 (full men missad tankning emellan) => hoppas över
    fillups = [_f(1, 1000, 40), _f(2, 1500, 35, missed=True)]
    cons = _consumption_per_fillup(fillups)
    assert cons == {}
    assert _avg_consumption(fillups) is None


def test_flera_giltiga_intervall_viktas():
    # 1000 -> 1500 (35L/500) och 1500 -> 1700 (14L/200=7.0)
    # Viktat: (35+14)/(500+200)*100 = 49/700*100 = 7.0
    fillups = [_f(1, 1000, 40), _f(2, 1500, 35), _f(3, 1700, 14)]
    cons = _consumption_per_fillup(fillups)
    assert round(cons[2], 2) == 7.0
    assert round(cons[3], 2) == 7.0
    assert round(_avg_consumption(fillups), 2) == 7.0
