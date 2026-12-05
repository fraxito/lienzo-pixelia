# Lienzo Pixelia

Práctica de la **Sesión 13 de Sistemas Operativos**: empaquetar una app en un contenedor, subirla a GitHub y publicarla en Internet con Render.

La app ya está hecha. Tiene dos páginas:

| Página | Qué hace |
|---|---|
| `/` | **Lienzo compartido.** Todo el que abre la URL pinta en el mismo lienzo, en directo. |
| `/rayosx` | **Rayos X.** Lo que ve el programa desde dentro de su contenedor: su PID, el núcleo, los procesos y el límite de memoria del cgroup (Sesión 11). |

Vuestro trabajo es el **Dockerfile**: tiene 4 huecos (`____`).

---

## 0 · Antes de empezar

- Una cuenta de GitHub.
- Una cuenta de Render: <https://render.com>, entrad con «GitHub». Usaremos el plan Free, que es gratuito.
- Docker, en una de estas dos opciones:
  - **Plan A, vuestra VM Ubuntu:**
    ```bash
    sudo apt update && sudo apt install -y docker.io git gh
    sudo usermod -aG docker $USER   # después, cerrad sesión y volved a entrar
    docker run --rm hello-world     # si sale «Hello from Docker!», todo bien
    ```
  - **Plan B, GitHub Codespaces:** en vuestro repositorio, *Code → Codespaces → Create codespace*. Trae Docker y git ya configurados. Es gratis hasta 120 horas-núcleo al mes.

## 1 · Vuestra copia del repositorio

1. En el repositorio del profesor, pulsad **Use this template → Create a new repository**. Que sea **público**.
2. En la VM:
   ```bash
   gh auth login                    # GitHub.com → HTTPS → Login with a web browser
   gh repo clone VUESTRO_USUARIO/lienzo-pixelia
   cd lienzo-pixelia
   ```

## 2 · Rellenad el Dockerfile y construid la imagen

```bash
nano Dockerfile                     # rellenad los 4 huecos
docker build -t lienzo .
docker images lienzo                # ¿cuánto pesa?
docker history lienzo               # una línea por capa
```

## 3 · Arrancadlo en vuestra máquina

```bash
docker run --rm -p 8000:8000 -e EQUIPO="Vuestro nombre" -e COLOR="#D64545" lienzo
```

Abrid <http://localhost:8000> y <http://localhost:8000/rayosx>. Probadlo también con un límite de memoria:

```bash
docker run --rm -p 8000:8000 -m 256m lienzo
```

Para parar: `Ctrl+C`. En otra terminal: `docker ps`, `docker logs <id>` y `docker stop <id>`.

## 4 · Subidlo a GitHub

```bash
git add Dockerfile
git commit -m "Dockerfile del lienzo"
git push
```

**Nunca** subáis un fichero `.env` ni ninguna clave: el `.gitignore` ya lo impide. Las claves van en el panel de Render.

## 5 · Publicadlo en Render

1. **New → Web Service → Git Provider**, y elegid vuestro repositorio `lienzo-pixelia`.
2. **Language: Docker.** No hace falta indicar *Build Command* ni *Start Command*: los pone el Dockerfile.
3. **Instance Type: Free.**
4. **Environment Variables:** `EQUIPO`, `COLOR` y `CLAVE` (la clave inventadla; sirve para borrar el lienzo).
5. **Deploy Web Service.** Mirad los logs: veréis vuestro `docker build` en sus servidores.
6. Cuando ponga **Live**, abrid la URL `https://….onrender.com`.

## 6 · El bucle: cambiar → push → desplegado

Cambiad algo visible, por ejemplo el título en `templates/lienzo.html`. Después:

```bash
git commit -am "Nuevo título" && git push
```

Render lo vuelve a construir y lo despliega solo. En `/rayosx`, la tarjeta «Versión desplegada» muestra el commit que está en marcha.

---

## Si algo falla

| Síntoma | Causa probable | Solución |
|---|---|---|
| `permission denied … docker.sock` | Vuestro usuario no está en el grupo `docker` | `sudo usermod -aG docker $USER`, cerrad sesión y volved a entrar |
| El navegador no conecta con `localhost:8000` | La app escucha en `127.0.0.1` dentro del contenedor, o falta `-p` | `--bind 0.0.0.0:$PORT` en el `CMD` y `-p 8000:8000` en `docker run` |
| `port is already allocated` | Ya hay otro contenedor en ese puerto | `docker ps` y `docker stop <id>`, o usad `-p 8001:8000` |
| Render: *No open ports detected* | La app no escucha en `0.0.0.0:$PORT` | Revisad el `CMD` del Dockerfile |
| La primera visita tarda casi un minuto | El plan gratuito se duerme tras 15 min sin visitas | Normal: se está despertando |
| El dibujo desaparece | … | Lo descubriremos en clase |

## Comprobación rápida de la API

```bash
curl localhost:8000/salud
curl localhost:8000/api/rayosx
```
