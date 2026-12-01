"""Trabajar en varios proyectos dentro de UNA sesión del DAW: cada uno recibe su tiempo, en
los proyectos y en el registro de la sesión. Y si macOS no deja leer el proyecto, el timer lo
dice (no reparte en silencio todo al proyecto elegido a mano)."""
import pytest

import live_timer as L
from conftest import OS, open_daw, step


def title(app, t):
    """Cambia el título del DAW (las pruebas corren el tiempo más rápido que los 3 s reales
    entre lecturas, así que se pide leerlo ya)."""
    OS.title = t
    app._title_t = 0


def _close(app):
    OS.running = False
    app.last_proc_check = -1e9
    step(app, 1)
    return L.load_json(L.DATA_FILE)["sesiones"][-1]


@pytest.mark.parametrize("estilo", ["mac12", "win"])
def test_tres_proyectos_en_una_sesion(fresh, estilo):
    app = fresh
    app.conf["proyecto"] = "Elegido a mano"
    names = ["AG REMIX BLOODLINE", "CRAZY SYNTHS", "HYPE+"]
    tit = (lambda n: n) if estilo == "mac12" else (lambda n: f"{n} [{n} Project] - Ableton Live 12 Suite")
    title(app, tit(names[0]))
    open_daw(app)
    step(app, 40 * 60)
    title(app, tit(names[1]))
    step(app, 25 * 60)
    title(app, tit(names[2]))
    step(app, 15 * 60)
    title(app, tit(names[0]))                      # vuelve al primero
    step(app, 10 * 60)
    s = _close(app)
    pj = s["proyectos"]
    assert pj[names[0]] == pytest.approx(50 * 60, abs=10)
    assert pj[names[1]] == pytest.approx(25 * 60, abs=10)
    assert pj[names[2]] == pytest.approx(15 * 60, abs=10)
    assert "Elegido a mano" not in pj
    p = app.data["proyectos"]
    for n in names:
        assert p[n]["sesiones"] == 1, "cada proyecto cuenta la sesión en la que se trabajó"


def test_titulo_de_carga_no_se_lleva_el_tiempo(fresh):
    """Mientras Live abre otro set el título puede quedar un instante sin nombre."""
    app = fresh
    OS.title = "Uno"
    open_daw(app)
    step(app, 600)
    title(app, "Ableton Live 12 Suite")
    step(app, 4)
    title(app, "Dos")
    step(app, 600)
    pj = app.session_proj
    assert pj["Uno"] == pytest.approx(600, abs=4) and pj["Dos"] == pytest.approx(600, abs=4)
    assert pj.get(L.SIN_PROYECTO, 0) <= 8


def test_sin_permiso_se_ve_en_el_timer(fresh, monkeypatch):
    app = fresh
    monkeypatch.setattr(L, "SYSTEM", "Darwin")
    OS.title = ""                                     # macOS no deja leer el título
    open_daw(app)
    step(app, 10)
    assert app.title_seen is False
    assert "sin permiso" in app.proj_text(2000, app.cv.itemcget(app.proj_it, "font")).lower()
    OS.title = "HYPE+"
    app._title_t = 0
    step(app, 4)
    assert app.title_seen is True and app.project_name() == "HYPE+"
    assert "sin permiso" not in app.proj_text(2000, app.cv.itemcget(app.proj_it, "font")).lower()


def test_aviso_de_permiso_una_vez_por_dia(fresh, monkeypatch):
    app = fresh
    shown = []
    monkeypatch.setattr(L, "SYSTEM", "Darwin")
    monkeypatch.setattr(L, "FROZEN", True)
    monkeypatch.setattr(L, "mac_ax_trusted", lambda prompt=False: False, raising=False)
    monkeypatch.setattr(app, "permission_help", lambda motivo="top": shown.append(motivo))
    app.conf.pop("aviso_permiso_proyectos", None)
    OS.title = ""
    open_daw(app)
    for _ in range(10):
        app._title_t = 0
        step(app, 3)
    assert shown == ["proyectos"], "se explica una sola vez"
    app.title_seen = None
    app._title_miss = 0
    for _ in range(4):
        app._title_t = 0
        step(app, 3)
    assert shown == ["proyectos"], "y no otra vez el mismo día"


def test_con_permiso_no_hay_aviso(fresh, monkeypatch):
    app = fresh
    shown = []
    monkeypatch.setattr(L, "SYSTEM", "Darwin")
    monkeypatch.setattr(L, "FROZEN", True)
    monkeypatch.setattr(L, "mac_ax_trusted", lambda prompt=False: True, raising=False)
    monkeypatch.setattr(app, "permission_help", lambda motivo="top": shown.append(motivo))
    app.conf.pop("aviso_permiso_proyectos", None)
    OS.title = ""
    open_daw(app)
    for _ in range(5):
        app._title_t = 0
        step(app, 3)
    assert shown == []


def test_dialogo_de_permiso_para_proyectos(fresh):
    app = fresh
    app.permission_help("proyectos")
    w = app._perm_win
    w.update()
    texts = [c.cget("text") for c in w.winfo_children() if isinstance(c, L.tk.Label)]
    assert any("detectar el proyecto" in t for t in texts)
    assert any("Accesibilidad" in t for t in texts)
    w.destroy()


def test_cambio_de_proyecto_con_el_timer_al_frente(fresh):
    """En Mac el timer puede quedar como app activa al mostrarse (o mientras usas Ajustes):
    igual tiene que ver que cambiaste de proyecto en el DAW."""
    app = fresh
    title(app, "AG REMIX BLOODLINE")
    open_daw(app)
    step(app, 60)
    OS.front = "self"
    step(app, 5)
    assert app.counting
    title(app, "CRAZY SYNTHS")
    step(app, 60)
    title(app, "HYPE+")
    step(app, 60)
    pj = app.session_proj
    assert pj["AG REMIX BLOODLINE"] == pytest.approx(65, abs=3)
    assert pj["CRAZY SYNTHS"] == pytest.approx(60, abs=3)
    assert pj["HYPE+"] == pytest.approx(60, abs=3)


def test_reparar_permiso_solo_si_no_funciona(fresh, monkeypatch):
    """Tras actualizar desde una versión firmada distinto, macOS muestra el interruptor activado
    pero no lo aplica: el timer quita esa entrada vieja (y solo si el permiso NO funciona)."""
    calls = []
    monkeypatch.setattr(L, "SYSTEM", "Darwin")
    monkeypatch.setattr(L, "FROZEN", True)
    monkeypatch.setattr(L.subprocess, "run",
                        lambda a, **k: calls.append(a) or type("R", (), {"returncode": 0})())
    monkeypatch.setattr(L, "mac_ax_trusted", lambda prompt=False: True, raising=False)
    assert L.ax_repair() is False and calls == [], "un permiso que sirve no se toca"
    monkeypatch.setattr(L, "mac_ax_trusted", lambda prompt=False: False, raising=False)
    assert L.ax_repair() is True
    assert calls == [["/usr/bin/tccutil", "reset", "Accessibility", "com.aleksandergaux.livetimer"]]


def test_abrir_accesibilidad_repara_y_registra(monkeypatch):
    seq = []
    monkeypatch.setattr(L, "SYSTEM", "Darwin")
    monkeypatch.setattr(L, "ax_repair", lambda: seq.append("reparar"))
    monkeypatch.setattr(L, "mac_ax_trusted", lambda prompt=False: seq.append(f"trusted({prompt})"),
                        raising=False)
    monkeypatch.setattr(L.subprocess, "Popen", lambda a, **k: seq.append(a[0]))
    L.open_accessibility_settings()
    assert seq == ["reparar", "trusted(True)", "open"]


def test_probar_de_nuevo_sin_permiso_ofrece_reiniciar(fresh, monkeypatch):
    app = fresh
    monkeypatch.setattr(L, "SYSTEM", "Darwin")
    monkeypatch.setattr(L, "mac_ax_trusted", lambda prompt=False: False, raising=False)
    app.permission_help("proyectos")
    w = app._perm_win
    w.update()
    labels = [c for c in w.winfo_children()[-1].winfo_children()] if w.winfo_children() else []
    retry = [b for b in labels if isinstance(b, L.tk.Label) and b.cget("text") == "Probar de nuevo"]
    assert retry
    retry[0].event_generate("<Button-1>")
    for _ in range(10):
        app.root.update()
        L.time.sleep(0.05)
    w2 = app._perm_win
    w2.update()
    texts = []
    for c in w2.winfo_children():
        texts += [c.cget("text")] if isinstance(c, L.tk.Label) else \
                 [x.cget("text") for x in c.winfo_children() if isinstance(x, L.tk.Label)]
    assert "Reiniciar el timer" in texts
    assert any("todavía no le da el permiso" in t for t in texts)
    w2.destroy()
