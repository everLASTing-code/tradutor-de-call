"""Coisas do Mac pro programa (mesmas funcoes do janela_win.py, pro .pyw nao precisar saber em que sistema esta).

- A janela cobre a area util do monitor, e transparente e so as pecas da pagina aparecem. Como no Mac nao existe
  "recortar" a janela, ela deixa o clique passar pro que esta embaixo sempre que o mouse nao esta em cima de uma peca
  (ignoresMouseEvents ligado e desligado conforme o mouse anda).
- Atalhos globais pelo Carbon (RegisterEventHotKey): funcionam com outro app na frente e nao pedem permissao.
- Invisivel em print e tela compartilhada: sharingType = none.
Tudo que mexe em janela roda na linha principal do app (o AppKit exige).
"""
import ctypes
import threading
import time

import AppKit
from Foundation import NSThread
from PyObjCTools import AppHelper

TITLE = "Ponte"     # o .pyw troca isso quando abre uma janela de teste com outro titulo
user32 = None       # (o .pyw usa no Windows; aqui nao existe)

# modificadores do Carbon (o .pyw combina MOD_CONTROL | MOD_SHIFT)
MOD_CONTROL, MOD_SHIFT, MOD_ALT, MOD_CMD = 0x1000, 0x0200, 0x0800, 0x0100
# teclas: o .pyw passa o codigo de tecla do Windows; aqui vira o codigo de tecla do Mac
_TECLAS = {ord("L"): 0x25, ord("H"): 0x04, ord("P"): 0x23, ord("R"): 0x0F,
           ord("1"): 0x12, ord("2"): 0x13, ord("3"): 0x14, 0x26: 0x7E, 0x28: 0x7D}

_S = {"win": None, "rects": [], "ign": None, "poll": False}


def _main(fn, *a):
    """Roda fn na linha principal e devolve o resultado (espera ate 5 s)."""
    if NSThread.isMainThread():
        return fn(*a)
    box, ev = {}, threading.Event()

    def run():
        try:
            box["r"] = fn(*a)
        except Exception as e:   # noqa: BLE001
            box["e"] = e
        finally:
            ev.set()
    AppHelper.callAfter(run)
    if not ev.wait(5):
        return None
    if "e" in box:
        raise box["e"]
    return box.get("r")


def _altura_tela0():
    """Altura do monitor principal: o Mac conta y de baixo pra cima; o programa conta de cima pra baixo."""
    return AppKit.NSScreen.screens()[0].frame().size.height


def _preparar(w):
    """Primeira vez que acha a janela: aparece em todas as mesas (Spaces) e por cima de app em tela cheia."""
    try:
        w.setCollectionBehavior_(w.collectionBehavior() | (1 << 0) | (1 << 8))   # canJoinAllSpaces | fullScreenAuxiliary
        w.setHasShadow_(False)
    except Exception as e:   # noqa: BLE001
        print("janela mac: nao preparou", repr(e), flush=True)
    if not _S["poll"]:
        _S["poll"] = True
        threading.Thread(target=_vigiar_mouse, daemon=True).start()


def hwnd(title=None):
    if _S["win"] is not None and not title:
        return _S["win"]

    def achar():
        for w in AppKit.NSApp.windows() if AppKit.NSApp else []:
            if str(w.title() or "") == (title or TITLE):
                return w
        return None
    w = _main(achar)
    if w is not None and not title:
        _S["win"] = w
        _main(_preparar, w)
    return w


def scale(h):
    """No Mac tudo ja e medido em pontos (a tela Retina nao muda as contas), entao a escala e sempre 1."""
    return 1.0


def _info(screen):
    if screen is None:
        return None
    vf, h0 = screen.visibleFrame(), _altura_tela0()
    x, w, hh = vf.origin.x, vf.size.width, vf.size.height
    y = h0 - (vf.origin.y + hh)
    try:
        sid = int(screen.deviceDescription()["NSScreenNumber"])
    except Exception:   # noqa: BLE001
        sid = 0
    return {"id": sid, "work": (int(x), int(y), int(w), int(hh))}


def monitor(h):
    return _main(lambda: _info(h.screen() or AppKit.NSScreen.mainScreen())) if h else None


def monitor_principal():
    return _main(lambda: _info(AppKit.NSScreen.screens()[0]))


def place(h, x, y, w, hh):
    if h:
        _main(lambda: h.setFrame_display_(AppKit.NSMakeRect(x, _altura_tela0() - y - hh, w, hh), True))


def mouse_down():
    return bool(AppKit.NSEvent.pressedMouseButtons() & 1)


def set_region(h, rects, dpr=None, largura_css=None):
    """Guarda onde estao as pecas (em pontos, a partir do canto de cima da janela).
    A pagina manda em pixels de tela (CSS x devicePixelRatio) junto com o dpr e a largura da pagina em CSS;
    a conversao pra pontos usa a largura real da janela, entao funciona com qualquer zoom."""
    if dpr and largura_css:
        try:
            k = float(h.frame().size.width) / float(largura_css) / float(dpr)
        except Exception:   # noqa: BLE001
            k = 1.0 / float(dpr)
        rects = [(x * k, y * k, w * k, hh * k) for (x, y, w, hh, *_r) in rects]
    else:
        rects = [(x, y, w, hh) for (x, y, w, hh, *_r) in rects]
    _S["rects"] = rects


def _vigiar_mouse():
    """Clique passa pro app de baixo quando o mouse nao esta em cima de nenhuma peca."""
    while True:
        time.sleep(0.03)
        w = _S["win"]
        if w is None:
            continue
        try:
            p = AppKit.NSEvent.mouseLocation()
            f = w.frame()
            x = p.x - f.origin.x
            y = f.origin.y + f.size.height - p.y
            dentro = any(rx - 2 <= x <= rx + rw + 2 and ry - 2 <= y <= ry + rh + 2 for rx, ry, rw, rh in _S["rects"])
            if _S["ign"] is False and mouse_down():   # arrastando painel ou a janela: nao solta no meio
                dentro = True
            ign = not dentro
            if ign != _S["ign"]:
                _S["ign"] = ign
                AppHelper.callAfter(w.setIgnoresMouseEvents_, ign)
        except Exception as e:   # noqa: BLE001
            print("vigia do mouse:", repr(e), flush=True)
            time.sleep(1)


def set_opacity(h, alpha):
    if h:
        _main(h.setAlphaValue_, float(max(0.3, min(1.0, alpha))))


def set_icon(h, path):
    """O icone do Mac vem do proprio .app (Info.plist)."""
    return None


def hide_from_capture(h):
    return set_capture_hidden(h, True)


def is_hidden_from_capture(h):
    return bool(h) and _main(lambda: int(h.sharingType()) == 0)


def set_capture_hidden(h, hide):
    if h:
        _main(h.setSharingType_, 0 if hide else 1)   # 0 = NSWindowSharingNone, 1 = ReadOnly
    return is_hidden_from_capture(h)


def toggle_capture(h):
    return set_capture_hidden(h, not is_hidden_from_capture(h))


def toggle_visible(h):
    if not h:
        return

    def f():
        app = AppKit.NSApp
        if h.isVisible() and app.isActive():
            h.orderOut_(None)
        else:
            h.makeKeyAndOrderFront_(None)
            app.activateIgnoringOtherApps_(True)
    _main(f)


def copy_text(text):
    def f():
        pb = AppKit.NSPasteboard.generalPasteboard()
        pb.clearContents()
        pb.setString_forType_(text, AppKit.NSPasteboardTypeString)
    _main(f)


def _webview(v):
    import WebKit
    if v.isKindOfClass_(WebKit.WKWebView):
        return v
    for s in v.subviews():
        r = _webview(s)
        if r is not None:
            return r
    return None


def set_zoom(h, z):
    """Zoom da pagina inteira (WKWebView pageZoom), igual ao ZoomFactor do Windows."""
    def f():
        wv = _webview(h.contentView())
        if wv is not None:
            wv.setPageZoom_(float(z))
    _main(f)


# ------------------------------------------------------------------ atalhos globais (Carbon)
class _HotKeyID(ctypes.Structure):
    _fields_ = [("signature", ctypes.c_uint32), ("id", ctypes.c_uint32)]


class _EventTypeSpec(ctypes.Structure):
    _fields_ = [("eventClass", ctypes.c_uint32), ("eventKind", ctypes.c_uint32)]


def _fcc(s):
    return int.from_bytes(s.encode("ascii"), "big")


_HANDLER = ctypes.CFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
_HK = {"cb": None, "refs": [], "fns": {}}


def hotkeys(bindings):
    """bindings = [(modificadores, tecla do Windows, funcao)]. Registra no Carbon, na linha principal."""
    def registrar():
        carbon = ctypes.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
        carbon.GetApplicationEventTarget.restype = ctypes.c_void_p
        carbon.InstallEventHandler.argtypes = [ctypes.c_void_p, _HANDLER, ctypes.c_uint32,
                                               ctypes.POINTER(_EventTypeSpec), ctypes.c_void_p,
                                               ctypes.POINTER(ctypes.c_void_p)]
        carbon.RegisterEventHotKey.argtypes = [ctypes.c_uint32, ctypes.c_uint32, _HotKeyID, ctypes.c_void_p,
                                               ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
        carbon.GetEventParameter.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                                             ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p]
        alvo = carbon.GetApplicationEventTarget()

        def ao_apertar(_next, event, _data):
            hk = _HotKeyID()
            if carbon.GetEventParameter(event, _fcc("----"), _fcc("hkid"), None, ctypes.sizeof(hk), None,
                                        ctypes.byref(hk)) == 0:
                fn = _HK["fns"].get(hk.id)
                if fn:   # fora da linha principal: o atalho pode chamar coisa demorada
                    threading.Thread(target=fn, daemon=True).start()
            return 0
        _HK["cb"] = _HANDLER(ao_apertar)   # guardado: se o Python soltar, o Mac chama memoria morta
        spec = _EventTypeSpec(_fcc("keyb"), 5)   # kEventClassKeyboard, kEventHotKeyPressed
        ref = ctypes.c_void_p()
        st = carbon.InstallEventHandler(alvo, _HK["cb"], 1, ctypes.byref(spec), None, ctypes.byref(ref))
        print("atalhos: handler", st, flush=True)
        for i, (mods, vk, fn) in enumerate(bindings, start=1):
            code = _TECLAS.get(vk)
            if code is None:
                continue
            _HK["fns"][i] = fn
            r = ctypes.c_void_p()
            st = carbon.RegisterEventHotKey(code, mods, _HotKeyID(_fcc("PNTE"), i), alvo, 0, ctypes.byref(r))
            if st != 0:
                print("atalho nao registrou:", hex(vk), st, flush=True)
            _HK["refs"].append(r)
    try:
        _main(registrar)
    except Exception as e:   # noqa: BLE001
        print("atalhos do Mac falharam:", repr(e), flush=True)
