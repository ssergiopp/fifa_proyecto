# ⚽ FIFA Data Pipeline

Pipeline completo de limpieza, validación y análisis del dataset FIFA con FastAPI, Pandas y Pydantic.

---

## 🗂 Estructura del proyecto

```
fifa_project/
│
├── data/
│   ├── fifa_players.csv          ← Dataset original (NO sube al repo)
│   └── fifa_players_clean.csv    ← Generado por el pipeline
│
├── cleaning.py      ← Funciones puras de limpieza + decorador @log_step
├── schemas.py       ← InputPlayerSchema y OutputPlayerSchema (Pydantic v2)
├── file_io.py       ← read_csv / write_csv
├── main.py          ← Pipeline completo desde consola
├── api.py           ← FastAPI con todos los endpoints
├── dashboard.html   ← Dashboard interactivo (abrir en el navegador)
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## ⚙️ Setup desde cero

### 1. Clonar o crear el repositorio

```bash
git init fifa_project
cd fifa_project
```

### 2. Instalar Python 3.11.9

Descarga desde https://www.python.org/downloads/release/python-3119/

Verifica:
```bash
python --version   # Python 3.11.9
```

### 3. Crear y activar el entorno virtual

```bash
# Crear
python -m venv venv

# Activar — Windows
venv\Scripts\activate

# Activar — Mac/Linux
source venv/bin/activate
```

### 4. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 5. Agregar el dataset

Descarga el dataset FIFA desde Kaggle:
https://www.kaggle.com/datasets/stefanoleone992/fifa-22-complete-player-dataset

Copia el archivo como: `data/fifa_players.csv`

---

## 🚀 Uso

### Ejecutar el pipeline desde consola

```bash
python main.py
```

### Levantar la API

```bash
uvicorn api:app --reload
```

Documentación interactiva: http://127.0.0.1:8000/docs

### Abrir el dashboard

Abre `dashboard.html` directamente en el navegador.
La API debe estar corriendo en `http://127.0.0.1:8000`.

---

## 📡 Endpoints

| Método | Ruta          | Descripción                              |
|--------|---------------|------------------------------------------|
| GET    | `/`           | Health check                             |
| GET    | `/procesar`   | Limpia el CSV fijo en disco              |
| POST   | `/upload`     | Sube CSV → estadísticas exploratorias    |
| POST   | `/clean`      | Sube CSV → pipeline completo + descarga  |
| POST   | `/validar`    | Valida lista JSON de jugadores           |
| POST   | `/correlacion`| Matriz de correlación                    |
| POST   | `/outliers`   | Detección de outliers por IQR            |
| POST   | `/datos`      | Valores crudos para gráficas             |

---

## 🔧 Comandos Git útiles

```bash
git add .
git commit -m "feat: pipeline FIFA completo"
git remote add origin https://github.com/TU_USUARIO/fifa_project.git
git push -u origin main
```

---

## 📦 Dataset FIFA — Columnas usadas

| Columna            | Tipo    | Validación                    |
|--------------------|---------|-------------------------------|
| `sofifa_id`        | int     | > 0                           |
| `short_name`       | str     | 1–60 caracteres               |
| `age`              | int     | 15–50                         |
| `overall`          | int     | 1–99                          |
| `potential`        | int     | 1–99, ≥ overall               |
| `value`            | float   | ≥ 0 (convertido de €100M)     |
| `wage`             | float   | ≥ 0 (convertido de €750K)     |
| `preferred_foot`   | str     | 'Left' o 'Right'              |
| `performance_tier` | str     | World Class / Elite / Pro / Amateur |
