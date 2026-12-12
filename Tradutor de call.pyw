"""Tradutor de call: programa de janela propria (sem navegador).

Ouve o que sai no fone/caixa do PC (o mesmo que o LAST escuta no Discord),
transcreve o ingles e mostra em PT. Fica flutuando por cima das outras janelas:
uma barra de pilulas e paineis pretos soltos, sem moldura (a janela e recortada no formato das pecas).
"""
import os
import socket
import sys
import threading

if os.environ.get("TRADUTOR_DEBUG_ARGV"):   # teste: anota com que argumentos cada copia do programa foi aberta
    with open(os.environ["TRADUTOR_DEBUG_ARGV"], "a", encoding="utf8") as _f:
        _f.write(f"{os.getpid()} <- {os.getppid()} {sys.argv!r}\n")
# Programa empacotado: bibliotecas (multiprocessing e cia.) abrem "o python" com -c pra rodar um ajudante.
# Empacotado, "o python" e o proprio Ponte: sem isto, cada ajudante abriria outra janela do Ponte, em cadeia.
if getattr(sys, "frozen", False) and len(sys.argv) > 1 and sys.argv[1].startswith("-") \
        and not sys.argv[1].startswith(("--", "-psn")):
    import multiprocessing
    multiprocessing.freeze_support()   # se for ajudante do multiprocessing, roda e sai aqui
    if "-c" in sys.argv:
        _i = sys.argv.index("-c")
        _code, sys.argv = sys.argv[_i + 1], ["-c"] + sys.argv[_i + 2:]
        exec(_code, {"__name__": "__main__"})
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ["PYTHONIOENCODING"] = "utf-8"
# pasta do que e da pessoa (config, notas, transcricoes, log). Instalado pelo .exe fica em %LOCALAPPDATA%\TradutorDeCall;
# na pasta do projeto e a propria pasta. (mesma regra do tradutor.py)
FROZEN = bool(getattr(sys, "frozen", False))
IS_MAC = sys.platform == "darwin"   # (12/12) versao pra Mac: janela_mac no lugar do janela_win
if IS_MAC:
    _dados_inst = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "Ponte")
else:
    _dados_inst = os.path.join(os.environ.get("LOCALAPPDATA") or HERE, "TradutorDeCall")
DATA = os.environ.get("TRADUTOR_DADOS") or (_dados_inst if FROZEN else HERE)
os.makedirs(DATA, exist_ok=True)

if "--testar-placa" in sys.argv:   # 30/11: teste da placa num processo separado (se morrer, morre so o teste)
    sys.stdout = sys.stderr = open(os.devnull, "w")
    import tradutor
    sys.exit(tradutor.testar_placa(sys.argv[sys.argv.index("--testar-placa") + 1:]))

# sem console: tudo que o programa imprime vai pra um arquivo de log
log_path = os.path.join(DATA, "tradutor_log_teste.txt" if os.environ.get("TRADUTOR_TESTE") == "1" else "tradutor_log.txt")
try:   # guarda o log da vez anterior (se travou, o motivo fica la)
    if os.path.exists(log_path):
        os.replace(log_path, log_path.replace(".txt", "_anterior.txt"))
except OSError:
    pass
_log = open(log_path, "w", encoding="utf-8", buffering=1)
sys.stdout = sys.stderr = _log

import webview  # noqa: E402
if IS_MAC:
    import janela_mac as janela_win  # noqa: E402  (mesmas funcoes, feitas pro Mac)
else:
    import janela_win  # noqa: E402

PORT = int(os.environ.get("TRADUTOR_PORTA") or 8770)
URL = f"http://{'127.0.0.1' if sys.platform == 'darwin' else 'localhost'}:{PORT}"   # Mac: "localhost" faz o sistema pedir permissao de rede local
# janela de teste (so pra conferir o visual sem mexer na janela que o LAST esta usando):
# TRADUTOR_TESTE=1 abre com outro titulo, nao esconde de print e grava os recortes num arquivo
TESTE = os.environ.get("TRADUTOR_TESTE") == "1"
TITLE = "Ponte (teste)" if TESTE else "Ponte"   # nome do app (LAST 27/11: "muda o nome")
janela_win.TITLE = TITLE
# janela "invisivel": so aparecem as pecas recortadas. (30/11) larga pra caber notas e respostas grudadas do lado
def _tela():
    if IS_MAC:
        return 1920, 1080   # no Mac a janela ainda nao existe aqui; o tamanho certo vem do monitor_principal
    try:
        u = janela_win.user32
        k = (u.GetDpiForSystem() / 96.0) if hasattr(u, "GetDpiForSystem") else 1.0
        return int(u.GetSystemMetrics(0) / k), int(u.GetSystemMetrics(1) / k)
    except Exception:
        return 1920, 1080


SCREEN_W, SCREEN_H = _tela()
# (30/11, LAST) a janela ocupa a area util do monitor onde esta (so os paineis aparecem, o resto e recortado),
# e o conteudo ganha um zoom proporcional ao monitor: 1920x1080 = 100%, 1366x768 = ~71%, 2560x1440 = ~133%.
try:
    if IS_MAC:   # o Mac ja mede em pontos; NSScreen funciona antes do app abrir
        import AppKit
        _vf, _h0 = AppKit.NSScreen.screens()[0].visibleFrame(), AppKit.NSScreen.screens()[0].frame().size.height
        _p = (int(_vf.origin.x), int(_h0 - _vf.origin.y - _vf.size.height), int(_vf.size.width), int(_vf.size.height))
    else:
        _k0 = (janela_win.user32.GetDpiForSystem() / 96.0) if hasattr(janela_win.user32, "GetDpiForSystem") else 1.0
        _p = tuple(int(v / _k0) for v in janela_win.monitor_principal()["work"])   # create_window mede em pixels logicos
except Exception:
    _p = (0, 0, SCREEN_W, SCREEN_H)
WIN_X, WIN_Y, WIN_W, WIN_H = _p
SPLASH_RECT = ((WIN_W - 300) // 2, 14, 300, 52, 26)   # x, y, largura, altura, raio da pilula de carregamento (px CSS)

SPLASH = """<!doctype html><html><body style="margin:0;background:#0b0b0d;color:#f4f4f2;overflow:hidden;
font-family:Segoe UI,system-ui,sans-serif">
<div style="position:fixed;left:calc(50% - 150px);top:14px;width:300px;height:52px;display:flex;align-items:center;
justify-content:center;gap:10px;font-size:13.5px;font-weight:600">
<span style="width:8px;height:8px;border-radius:50%;background:#ffd200;flex:none;animation:p .9s ease-in-out infinite alternate"></span>
<span id="t" style="white-space:nowrap">Preparando o tradutor…</span></div>
<style>@keyframes p{from{opacity:.25}to{opacity:1}}</style></body></html>"""
if IS_MAC:   # janela transparente: o fundo some e a pilula ganha o proprio fundo
    SPLASH = SPLASH.replace("background:#0b0b0d;color", "background:transparent;color").replace(
        "font-size:13.5px;font-weight:600", "font-size:13.5px;font-weight:600;background:#0b0b0d;border-radius:26px")


def conf_get(chave, padrao):
    try:
        import json
        with open(os.path.join(DATA, "config.json"), encoding="utf8") as f:
            return json.load(f).get(chave, padrao)
    except Exception:
        return padrao


def conf_set(chave, v):
    try:
        import tradutor
        conf = tradutor.load_conf()
        conf[chave] = v
        tradutor.save_conf(conf)
    except Exception as e:
        print("nao salvou", chave, repr(e), flush=True)


BASE_W, BASE_H = 1920, 1040   # tela em que o layout foi desenhado (1080p tirando a barra de tarefas)
TELA = {"chave": None, "zoom": 1.0}


def zoom_do_monitor(work):
    """Zoom do conteudo: proporcional ao monitor, vezes o "Tamanho do app" de Ajustes (a pessoa aumenta se quiser)."""
    _, _, w, h = work
    k = janela_win.scale(janela_win.hwnd())   # 125%/150% do Windows ja aumentam tudo; o zoom mede em pixels logicos
    base = max(0.6, min(1.6, min(w / k / BASE_W, h / k / BASE_H)))
    user = max(0.7, min(1.5, float(conf_get("tamanho_app", 100)) / 100))
    return round(base * user, 3)


def set_zoom(window, z):
    """Zoom da pagina inteira (WebView2 ZoomFactor): letras, paineis e recorte da janela andam juntos."""
    if IS_MAC:
        try:
            janela_win.set_zoom(window.native, z)
            TELA["zoom"] = z
        except Exception as e:
            print("zoom nao aplicou:", repr(e), flush=True)
        return
    try:
        from System import Action
        f = window.native
        f.Invoke(Action(lambda: setattr(f.webview, "ZoomFactor", float(z))))
        TELA["zoom"] = z
    except Exception as e:
        print("zoom nao aplicou:", repr(e), flush=True)


def ajustar_tela(window, forcar=False):
    """Encaixa a janela na area util do monitor onde ela esta e acerta o zoom. Nao mexe enquanto arrasta."""
    h = janela_win.hwnd()
    m = janela_win.monitor(h)
    if not m or (janela_win.mouse_down() and not forcar):
        return
    chave = (m["id"], m["work"], conf_get("tamanho_app", 100))
    if chave == TELA["chave"] and not forcar:
        return
    TELA["chave"] = chave
    x, y, w, hh = m["work"]
    janela_win.place(h, x, y, w, hh)
    z = zoom_do_monitor(m["work"])
    set_zoom(window, z)
    print(f"tela: monitor {w}x{hh} em ({x},{y}), zoom {z:.0%}", flush=True)


def vigiar_tela(window):
    """Trocou de monitor (arrastou pro outro) ou mudou a resolucao: encaixa de novo."""
    import time
    while True:
        time.sleep(1.0)
        try:
            ajustar_tela(window)
        except Exception as e:
            print("vigia da tela:", repr(e), flush=True)
            time.sleep(10)


def load_invisivel():
    """Ajustes -> "No print e na tela compartilhada" (config.json, campo invisivel; padrao: invisivel)."""
    try:
        import json
        with open(os.path.join(DATA, "config.json"), encoding="utf8") as f:
            return json.load(f).get("invisivel", True) is not False
    except Exception:
        return True


def save_invisivel(v):
    try:
        import tradutor
        conf = tradutor.load_conf()
        conf["invisivel"] = bool(v)
        tradutor.save_conf(conf)
        tradutor.broadcast({"type": "capture", "v": bool(v)})
    except Exception as e:
        print("nao salvou invisivel:", repr(e), flush=True)


def toggle_capture_key():
    import tradutor
    h = janela_win.toggle_capture(janela_win.hwnd())
    save_invisivel(h)
    tradutor.broadcast({"type": "toast", "text": "Invisível no print" if h else "Agora aparece no print"})


def port_busy():
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def ponte_vivo():
    """O Ponte que esta na porta ainda transcreve? (30/11: um Ponte travado/fechando segurava a porta
    e a janela nova so mostrava ele, parado.)"""
    import json
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/saude", timeout=3) as r:
            d = json.loads(r.read())
        return d.get("parado", 0) < 30 or d.get("fila", 0) < 60
    except Exception:
        return False


def dono_da_porta():
    import subprocess
    if IS_MAC:
        out = subprocess.run(["lsof", "-nP", f"-iTCP:{PORT}", "-sTCP:LISTEN", "-t"], capture_output=True, text=True).stdout
        return int(out.split()[0]) if out.split() else None
    out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                         creationflags=0x08000000).stdout
    for ln in out.splitlines():
        c = ln.split()
        if len(c) >= 5 and c[1].endswith(f":{PORT}") and c[3] == "LISTENING":
            return int(c[4])
    return None


def liberar_porta():
    """True se a porta ficou livre pra este Ponte abrir; False se tem outro Ponte bom rodando (mostra ele)."""
    import subprocess
    import time
    for _ in range(8):   # copia que travou pode levar uns segundos pra terminar de fechar
        if not port_busy():
            return True
        if ponte_vivo():
            return False
        time.sleep(1)
    pid = dono_da_porta()
    if pid and pid != os.getpid() and IS_MAC:
        nome = subprocess.run(["ps", "-p", str(pid), "-o", "comm="], capture_output=True, text=True).stdout.lower()
        if "python" in nome or "ponte" in nome:   # so fecha o proprio Ponte travado, nunca outro programa
            print("Ponte travado na porta (pid", pid, "): fechando", flush=True)
            subprocess.run(["kill", "-9", str(pid)], capture_output=True)
    elif pid and pid != os.getpid():
        nome = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True,
                              text=True, creationflags=0x08000000).stdout.lower()
        if "python" in nome or "tradutordecall" in nome:   # so fecha o proprio Ponte travado, nunca outro programa
            print("Ponte travado na porta (pid", pid, "): fechando", flush=True)
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, creationflags=0x08000000)
    for _ in range(15):
        if not port_busy():
            return True
        time.sleep(1)
    return False


class Api:
    """Funcoes que a pagina chama de dentro da janela."""
    def __init__(self):
        self._window = None
        self._top = conf_get("por_cima", False) is True

    def toggle_top(self):
        self._top = not self._top
        self._window.on_top = self._top
        conf_set("por_cima", self._top)
        return self._top

    def get_top(self):
        return self._top

    def get_tamanho(self):
        return int(conf_get("tamanho_app", 100))

    def set_tamanho(self, v):
        """Ajustes -> Tamanho do app (70% a 150%), por cima do zoom do monitor."""
        conf_set("tamanho_app", max(70, min(150, int(v))))
        ajustar_tela(self._window, forcar=True)
        return TELA["zoom"]

    def tela_pronta(self):
        """A pagina carregou: zoom de novo (trocar de pagina pode voltar o zoom pra 100%)."""
        ajustar_tela(self._window, forcar=True)

    def is_app(self):
        return True

    def plataforma(self):
        return "mac" if IS_MAC else "win"

    def shape(self, rects, dpr=None, largura_css=None):
        """A pagina manda o retangulo de cada peca visivel (em pixels reais) e a janela e recortada nelas.
        (No Mac a janela nao recorta: ela deixa o clique passar fora das pecas; dpr e largura convertem pra pontos.)"""
        try:
            if IS_MAC:
                janela_win.set_region(janela_win.hwnd(), [tuple(r) for r in rects], dpr, largura_css)
            else:
                janela_win.set_region(janela_win.hwnd(), [tuple(r) for r in rects])
            if TESTE:
                import json
                with open(os.path.join(DATA, ".teste_recorte.json"), "w") as f:
                    json.dump(rects, f)
        except Exception as e:
            print("erro no recorte:", repr(e), flush=True)
        return True

    def get_capture(self):
        """True = invisivel em print e tela compartilhada."""
        return janela_win.is_hidden_from_capture(janela_win.hwnd())

    def set_capture(self, hide):
        h = janela_win.set_capture_hidden(janela_win.hwnd(), bool(hide))
        save_invisivel(h)
        return h

    def close(self):
        os._exit(0)

    def set_opacity(self, v):
        self._alpha = max(0.3, min(1.0, float(v)))
        janela_win.set_opacity(janela_win.hwnd(), self._alpha)
        return self._alpha


def setup_hotkeys(api):
    """Atalhos que funcionam mesmo com o Discord na frente."""
    import tradutor
    C, S = janela_win.MOD_CONTROL, janela_win.MOD_SHIFT

    def toggle_pause():
        tradutor.set_paused(not tradutor.state["paused"])

    def copy_sug(n):
        def f():
            if len(tradutor.last_sugs) >= n:
                janela_win.copy_text(tradutor.last_sugs[n - 1]["en"])
                tradutor.broadcast({"type": "copied", "n": n})
        return f

    def opacity(delta):
        def f():
            v = api.set_opacity(getattr(api, "_alpha", 1.0) + delta)
            tradutor.broadcast({"type": "opacity", "v": v})
        return f

    janela_win.hotkeys([
        (C | S, ord("L"), toggle_pause),                      # Ctrl+Shift+L  ligar / desligar a captacao
        (C | S, ord("H"), lambda: janela_win.toggle_visible(janela_win.hwnd())),  # Ctrl+Shift+H esconder
        (C | S, ord("P"), toggle_capture_key),               # Ctrl+Shift+P liga/desliga invisivel no print
        (C | S, ord("R"), lambda: tradutor.broadcast({"type": "suggest_now"})),  # Ctrl+Shift+R pedir respostas
        (C | S, ord("1"), copy_sug(1)),                      # Ctrl+Shift+1/2/3 copiar sugestao
        (C | S, ord("2"), copy_sug(2)),
        (C | S, ord("3"), copy_sug(3)),
        (C | S, 0x26, opacity(+0.1)),                         # Ctrl+Shift+seta cima: mais opaco
        (C | S, 0x28, opacity(-0.1)),                         # Ctrl+Shift+seta baixo: mais transparente
    ])


def splash_region():
    """Enquanto carrega, a janela e so uma pilula pequena (nada de retangulo preto gigante na tela)."""
    import time
    for _ in range(40):
        h = janela_win.hwnd()
        if h:
            k = janela_win.scale(h)
            x, y, w, hh, r = SPLASH_RECT
            janela_win.set_region(h, [(x * k, y * k, w * k, hh * k, r * k)])
            return
        time.sleep(0.05)


def boot(window, api):
    api._window = window
    splash_region()
    if not TESTE and load_invisivel():
        print("invisivel em print/compartilhamento:", janela_win.hide_from_capture(janela_win.hwnd()))
    _ico = os.path.join(getattr(sys, "_MEIPASS", HERE), "icone", "icone.ico")
    if os.path.isfile(_ico):
        janela_win.set_icon(janela_win.hwnd(), _ico)
    try:
        if not port_busy() or liberar_porta():
            # primeira abertura num PC novo: baixa os arquivos da placa e libera o download dos modelos,
            # mostrando na pilula o que esta fazendo
            import primeira_vez
            import time

            def status(t):
                try:
                    window.evaluate_js("document.getElementById('t').textContent=" + __import__("json").dumps(t))
                except Exception:
                    pass
            # atualizacao automatica (so instalado): se a versao nova ja foi baixada da outra vez, instala agora
            auto_upd = FROZEN and not TESTE and os.environ.get("TRADUTOR_SEM_ATUALIZAR") != "1"
            if auto_upd:
                import atualizar
                try:
                    _v = open(os.path.join(getattr(sys, "_MEIPASS", HERE), "versao.txt"), encoding="utf8").read().strip()
                except Exception:
                    _v = "0"
                pend = atualizar.pendente(DATA, _v)
                if pend:
                    status("Atualizando pra versão nova…")
                    print("instalando atualizacao:", pend)
                    atualizar.instalar(pend)
                    time.sleep(1.0)
                    os._exit(0)
            primeira_vez.preparar(DATA, status)
            baixando = os.environ.get("HF_HUB_OFFLINE") != "1"
            pronto = threading.Event()

            def contador():   # enquanto os modelos baixam, mostra quanto ja veio
                while not pronto.wait(1.5):
                    status(f"Baixando os modelos (só na primeira vez): {primeira_vez.tamanho_hub() / 1e6:,.0f} MB".replace(",", "."))
            if baixando:
                threading.Thread(target=contador, daemon=True).start()
            import tradutor

            def reabrir():   # o vigia achou a transcricao travada: abre outra copia e esta fecha (30/11)
                import subprocess
                args = [sys.executable] + ([] if FROZEN else [os.path.abspath(__file__)])
                subprocess.Popen(args, cwd=HERE, close_fds=True)
            tradutor.RESTART = reabrir
            try:
                tradutor.start(block=False)
            finally:
                pronto.set()
            setup_hotkeys(api)
            if auto_upd:   # baixa a proxima versao em segundo plano (instala na proxima abertura)
                threading.Thread(target=atualizar.baixar, args=(DATA, _v), daemon=True).start()
        window.load_url(URL)
        threading.Thread(target=vigiar_tela, args=(window,), daemon=True).start()
    except Exception as e:
        import traceback
        traceback.print_exc()
        janela_win.set_region(janela_win.hwnd(), [(0, 0, 4000, 4000, 0)])
        window.load_html(f"<body style='background:#09090a;color:#ff5a52;font-family:sans-serif;padding:24px'>"
                         f"<h3>Não abriu</h3><pre style='white-space:pre-wrap'>{e}</pre>"
                         f"<p style='color:#aaa'>Detalhes em {log_path}</p></body>")


if __name__ == "__main__":
    api = Api()
    win = webview.create_window(
        TITLE, html=SPLASH, js_api=api,
        width=WIN_W, height=WIN_H, x=WIN_X, y=WIN_Y, resizable=False,
        frameless=True, easy_drag=False, shadow=False,
        on_top=api._top, background_color="#0b0b0d", text_select=True, transparent=IS_MAC,
    )
    webview.start(boot, (win, api), gui="cocoa" if IS_MAC else "edgechromium", private_mode=False,
                  storage_path=os.path.join(DATA, ".janela_teste" if TESTE else ".janela"))
    os._exit(0)  # fecha captura e servidor junto com a janela
