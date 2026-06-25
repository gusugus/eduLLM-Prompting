FROM python:3.11-slim


# Crear usuario no-root (sintaxis para Debian/Ubuntu)
RUN groupadd -r -g 101 nodegroup && \
    useradd -r -u 101 -g nodegroup -m -s /bin/bash nodeuser

WORKDIR /app



# Instalar herramientas útiles para desarrollo
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    vim \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --upgrade pip

# Copiar SOLO requirements primero (para cachear)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# No copiar el código aquí - se montará como volumen
# COPY . .  # ← Comentar esta línea para desarrollo

# Exponer el puerto
EXPOSE 8000

# Comando con reload para desarrollo
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]