# ─────────────────────────────────────────────────────────────
#  Dockerfile del Lienzo Pixelia · rellena los 4 huecos (____)
#  Cada instrucción crea una CAPA de la imagen (overlay, S10-S11)
# ─────────────────────────────────────────────────────────────

# 1. Imagen base: Python 3.12 en su versión reducida («slim»)
#    Pista: busca «python» en hub.docker.com; la etiqueta es 3.12-slim
FROM ____

# Carpeta de trabajo dentro de la imagen
WORKDIR /app

# 2. Primero SOLO las dependencias. Si requirements.txt no cambia,
#    Docker reutiliza esta capa y el siguiente build tarda segundos.
COPY requirements.txt .
RUN ____

# 3. Después, el resto del código de la carpeta
COPY ____

# Que los print() y los logs salgan al momento (los veréis en Render)
ENV PYTHONUNBUFFERED=1
# Puerto por defecto. Render lo sobrescribe con el suyo (10000)
ENV PORT=8000

# 4. Arranque. OJO: python app.py escucha solo en 127.0.0.1... ¿quién llega ahí?
#    Pista: gunicorn --bind DIRECCIÓN:PUERTO --workers 1 --threads 8 app:app
#    Forma: CMD ["sh", "-c", "exec gunicorn ..."]  (sh sustituye $PORT
#    y exec hace que gunicorn pase a ser el PID 1)
CMD ____
