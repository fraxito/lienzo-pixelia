"""
Lienzo Pixelia · Sesión 13 de Sistemas Operativos (UNIE)

Una app pequeña con dos páginas:
  /        Lienzo compartido: todo el que abre la URL pinta en el mismo lienzo.
  /rayosx  Rayos X: lo que ve el programa desde DENTRO de su contenedor
           (PID, núcleo, procesos, límites de memoria del cgroup...).

No hace falta tocar este fichero para la práctica: el reto está en el Dockerfile.
"""
import os
import platform
import socket
import threading
import time

from flask import Flask, abort, jsonify, render_template, request

app = Flask(__name__)

# ---------------------------------------------------------------- configuración
# Se leen de variables de entorno: docker run -e EQUIPO=... o el panel de Render.
EQUIPO = os.environ.get("EQUIPO", "Pixelia")
COLOR = os.environ.get("COLOR", "#2E6DB4")
CLAVE = os.environ.get("CLAVE", "")  # para borrar el lienzo; NUNCA en GitHub

ANCHO, ALTO = 48, 27  # 16:9
PALETA = [
    "#FFFFFF", "#E4E4E4", "#888888", "#222222",
    "#FFA7D1", "#E50000", "#E59500", "#A06A42",
    "#E5D900", "#94E044", "#02BE01", "#00D3DD",
    "#0083C7", "#0000EA", "#CF6EE4", "#820080",
]

# ------------------------------------------------------------ estado en memoria
# Todo esto vive en la RAM del proceso. ¿Qué le pasa si el contenedor se reinicia?
cerrojo = threading.Lock()
lienzo = bytearray(ANCHO * ALTO)  # índice de color por píxel (0 = blanco)
version = 0
pinceladas = 0
ARRANQUE = time.time()
fuga = []  # memoria que se «pierde» a propósito (modo giro)


# ---------------------------------------------------------------- lienzo
@app.get("/")
def portada():
    return render_template("lienzo.html", equipo=EQUIPO, color=COLOR,
                           ancho=ANCHO, alto=ALTO, paleta=PALETA)


@app.get("/api/lienzo")
def ver_lienzo():
    with cerrojo:
        pixeles = lienzo.hex()
        v, p = version, pinceladas
    return jsonify(version=v, pinceladas=p, pixeles=pixeles,
                   vivo_desde=int(time.time() - ARRANQUE))


@app.post("/api/pixel")
def pintar():
    global version, pinceladas
    datos = request.get_json(silent=True) or {}
    try:
        x, y, c = int(datos["x"]), int(datos["y"]), int(datos["c"])
    except (KeyError, TypeError, ValueError):
        abort(400)
    if not (0 <= x < ANCHO and 0 <= y < ALTO and 0 <= c < len(PALETA)):
        abort(400)
    with cerrojo:
        lienzo[y * ANCHO + x] = c
        version += 1
        pinceladas += 1
    return jsonify(ok=True)


@app.post("/api/borrar")
def borrar():
    global version
    if not CLAVE or request.headers.get("X-Clave") != CLAVE:
        abort(403)
    with cerrojo:
        lienzo[:] = bytes(len(lienzo))
        version += 1
    return jsonify(ok=True)


# ---------------------------------------------------------------- rayos X
def leer(ruta):
    try:
        with open(ruta) as f:
            return f.read().strip()
    except OSError:
        return None


def a_mb(valor):
    try:
        n = int(valor)
    except (TypeError, ValueError):
        return None
    # cgroup v1 usa un número enorme para decir «sin límite»
    return None if n > 1 << 60 else round(n / 2**20, 1)


def memoria_cgroup():
    """Límite y uso de memoria del cgroup (S11). Prueba cgroup v2 y luego v1."""
    if os.path.exists("/sys/fs/cgroup/memory.max"):  # v2
        limite = leer("/sys/fs/cgroup/memory.max")
        return {"version": "v2",
                "limite_mb": None if limite == "max" else a_mb(limite),
                "uso_mb": a_mb(leer("/sys/fs/cgroup/memory.current"))}
    if os.path.exists("/sys/fs/cgroup/memory/memory.limit_in_bytes"):  # v1
        return {"version": "v1",
                "limite_mb": a_mb(leer("/sys/fs/cgroup/memory/memory.limit_in_bytes")),
                "uso_mb": a_mb(leer("/sys/fs/cgroup/memory/memory.usage_in_bytes"))}
    return {"version": "?", "limite_mb": None, "uso_mb": None}


def cpu_cgroup():
    cpu = leer("/sys/fs/cgroup/cpu.max")  # v2: "cuota periodo" o "max periodo"
    if cpu:
        cuota, periodo = cpu.split()
        return None if cuota == "max" else round(int(cuota) / int(periodo), 2)
    cuota = leer("/sys/fs/cgroup/cpu/cpu.cfs_quota_us")  # v1
    periodo = leer("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
    if cuota and periodo and int(cuota) > 0:
        return round(int(cuota) / int(periodo), 2)
    return None


def procesos():
    """Lo mismo que haría ps -e, pero leyendo /proc (la imagen slim no trae ps)."""
    lista = []
    for entrada in os.listdir("/proc"):
        if entrada.isdigit():
            orden = leer(f"/proc/{entrada}/cmdline")
            if orden:
                lista.append({"pid": int(entrada),
                              "orden": orden.replace("\x00", " ").strip()[:70]})
    return sorted(lista, key=lambda p: p["pid"])


def distribucion():
    for linea in (leer("/etc/os-release") or "").splitlines():
        if linea.startswith("PRETTY_NAME="):
            return linea.split("=", 1)[1].strip('"')
    return "?"


def rss_mb():
    for linea in (leer("/proc/self/status") or "").splitlines():
        if linea.startswith("VmRSS:"):
            return round(int(linea.split()[1]) / 1024, 1)
    return None


@app.get("/rayosx")
def rayosx():
    return render_template("rayosx.html", equipo=EQUIPO, color=COLOR)


@app.get("/api/rayosx")
def api_rayosx():
    commit = os.environ.get("RENDER_GIT_COMMIT", "")
    return jsonify(
        donde="Render" if os.environ.get("RENDER") == "true" else
              ("Docker" if os.path.exists("/.dockerenv") else "sin contenedor"),
        hostname=socket.gethostname(),
        pid=os.getpid(),
        ppid=os.getppid(),
        uid=os.getuid(),
        nucleo=platform.release(),
        distribucion=distribucion(),
        python=platform.python_version(),
        cpus_visibles=os.cpu_count(),
        cuota_cpu=cpu_cgroup(),
        memoria=memoria_cgroup(),
        rss_mb=rss_mb(),
        fuga_mb=len(fuga) * 16,
        procesos=procesos(),
        puerto=os.environ.get("PORT", "?"),
        commit=commit[:7] if commit else None,
        url=os.environ.get("RENDER_EXTERNAL_URL"),
        vivo_desde=int(time.time() - ARRANQUE),
    )


@app.post("/api/fuga")
def fugar():
    """Giro de guion: cada llamada retiene 16 MB más. Al pasar el límite del
    cgroup, el núcleo mata el proceso (OOM killer) y el contenedor se reinicia."""
    fuga.append(bytearray(16 * 2**20))
    return jsonify(fuga_mb=len(fuga) * 16, rss_mb=rss_mb())


@app.get("/salud")
def salud():
    return "ok"


if __name__ == "__main__":
    # Servidor de desarrollo de Flask: escucha SOLO en 127.0.0.1:5000.
    # Dentro de un contenedor, ¿quién puede conectarse a ese 127.0.0.1?
    app.run(port=5000)
