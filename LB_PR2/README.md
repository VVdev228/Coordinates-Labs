# LB-PR-2-Pozniakov-Volodymyr
## Позняков Володимир IПЗ-4.02 Лабораторна-Практична робота № 2

## Тема: Розробка додатку для візуалізації вимірювань радару
## Мета: Розробити додаток, який зчитує дані з емульованої вимірювальної частини радару, наданої у вигляді Docker image, та відображає задетектовані цілі на графіку в полярних координатах.

---

## 0. Підготовка середовища та запуск емулятора радару

#### Для роботи додатку необхідно спочатку завантажити та запустити Docker-контейнер з емулятором радару:

```bash
docker pull iperekrestov/university:radar-emulation-service
docker run --name radar-emulator -p 4000:4000 iperekrestov/university:radar-emulation-service
```

![0](0.png)
#### Рис. 1 — Docker-контейнер з емулятором радару запущено

#### Далі встановлюємо необхідні Python-залежності:

```bash
pip install -r requirements.txt
```

Залежності додатку (`requirements.txt`):
```
dash>=2.14.0
plotly>=5.18.0
websocket-client>=1.6.0
requests>=2.31.0
```

---

## 1. Архітектура додатку

#### Для реалізації обрано мову **Python** та фреймворк **Dash** (від Plotly), що дозволяє побудувати інтерактивний веб-інтерфейс з реактивними графіками без необхідності писати HTML/JS вручну. Основні компоненти:

| Компонент | Технологія | Призначення |
|-----------|------------|-------------|
| WebSocket клієнт | `websocket-client` | Зчитування даних з емулятора радару |
| Веб-інтерфейс | `Dash` | Побудова інтерактивного UI |
| Полярний графік | `Plotly` (Graph Objects) | Візуалізація цілей у полярних координатах |
| REST клієнт | `requests` | Зміна параметрів радару через API |
| Багатопотоковість | `threading` | Паралельне зчитування WebSocket-даних |

#### Принцип роботи додатку:

1. При запуску створюється окремий потік (`threading.Thread`) для WebSocket-з'єднання з емулятором.
2. Дані, що надходять від радару у форматі JSON, розпаковуються та обробляються: обчислюється відстань до цілі за формулою `R = (c × t) / 2`.
3. Кожна ціль зберігається у буфері (`deque`) з позначкою часу.
4. Dash-додаток з інтервалом 300 мс фільтрує застарілі цілі та оновлює полярний графік.

---

## 2. Розробка додатку для відображення цілей

#### Створено Python-скрипт `radar_app.py`, який запускає веб-сервер та підключається до WebSocket:

```bash
python radar_app.py
```

#### Після запуску відкриваємо браузер за адресою `http://127.0.0.1:8050`:

![1](1.png)
#### Рис. 2 — Інтерфейс додатку радарної візуалізації

#### Інтерфейс складається з:
- **Полярного графіка** — відображає задетектовані цілі у координатах (кут, відстань)
- **Статус-бару** — показує стан з'єднання, кількість оброблених пакетів та активних цілей
- **Панелі параметрів** — дозволяє змінювати конфігурацію радару
- **Таблиці останніх цілей** — виводить числові дані по задетектованих об'єктах
- **Журналу подій** — логує всі події підключення та оновлення параметрів

---

## 3. Обробка та візуалізація даних

#### Дані від WebSocket обробляються у функції `on_ws_message()`. Для кожного ехо-сигналу обчислюється відстань за формулою:

```python
def compute_distance_km(echo_time: float) -> float:
    """
    Обчислює відстань до цілі у кілометрах.
    Формула:  R = (c × t) / 2
    """
    distance_m = (SPEED_OF_LIGHT * echo_time) / 2
    return distance_m / 1000
```

#### Кожна ціль класифікується за рівнем потужності відбитого сигналу:

```python
def classify_power(power: float) -> str:
    if power >= 0.08:
        return "Сильний"
    elif power >= 0.04:
        return "Середній"
    else:
        return "Слабкий"
```

![2](2.png)
#### Рис. 3 — Функція обробки вхідних даних від WebSocket (Python)

---

## 4. Зміна параметрів радару через API

#### Додаток надає зручний інтерфейс для зміни параметрів радару. Параметри надсилаються на емулятор через REST API (метод PUT):

```python
def update_radar_config(measurements, rotation_speed, target_speed):
    payload = {
        "measurementsPerRotation": measurements,
        "rotationSpeed": rotation_speed,
        "targetSpeed": target_speed,
    }
    resp = requests.put(RADAR_API_URL, json=payload, timeout=5)
    return resp.status_code == 200
```

#### Доступні параметри:
- **Вимірювань на оберт** — кількість замірів за повний оберт антени (1–720)
- **Швидкість обертання** — швидкість антени у RPM (1–120)
- **Швидкість цілей** — швидкість руху об'єктів у км/год (0–2000)

![3](3.png)
#### Рис. 4 — Функція оновлення конфігурації радару через REST API (Python)

![4](4.png)
#### Рис. 5 — Побудова полярного графіка з даними цілей (Python)

---

## 5. Налаштування графіка — відстань та потужність

#### Радіальна вісь відображає відстань у кілометрах (діапазон 0–200 км). Маркери цілей мають різний колір та розмір залежно від потужності відбитого сигналу:

```python
def power_to_color(power: float) -> str:
    """Перетворює потужність у колір: зелений → жовтий → червоний."""
    clamped = max(0.0, min(1.0, power * 5))
    r = int(255 * min(1.0, clamped * 2))
    g = int(255 * max(0.0, 1.0 - clamped * 1.2))
    b = 30
    alpha = 0.5 + 0.5 * clamped
    return f"rgba({r},{g},{b},{alpha:.2f})"

def marker_size(power: float) -> float:
    """Розмір маркера залежно від потужності."""
    return 6 + power * 80
```

#### Шкала кольорів:
| Потужність | Колір | Рівень |
|------------|-------|--------|
| < 0.04 | 🟢 Зелений | Слабкий |
| 0.04–0.08 | 🟡 Жовтий | Середній |
| > 0.08 | 🔴 Червоний | Сильний |

![5](5.png)
#### Рис. 6 — Відображення цілей з різними рівнями потужності

---

## Повний код додатку

**radar_app.py**
```python
"""
Радар — Додаток для візуалізації вимірювань радару
Автор: Володимир Позняков IПЗ-4.02
Лабораторно-практичне заняття №2

Додаток підключається до емулятора вимірювальної частини радару
через WebSocket, обробляє ехо-сигнали та відображає задетектовані
цілі на полярному графіку у реальному часі.
"""

import json
import threading
import time
from collections import deque
from datetime import datetime

import requests
import websocket
import dash
from dash import dcc, html, Input, Output, State, callback_context
import plotly.graph_objects as go

# ─── Константи ───────────────────────────────────────────────────────────────

SPEED_OF_LIGHT = 299_792_458          # швидкість світла, м/с
RADAR_WS_URL = "ws://localhost:4000"  # WebSocket адреса емулятора
RADAR_API_URL = "http://localhost:4000/config"  # REST API адреса
TARGET_LIFETIME_SEC = 6               # час життя цілі на екрані (секунди)
MAX_LOG_ENTRIES = 80                  # максимальна кількість записів у лозі
PLOT_UPDATE_INTERVAL_MS = 300         # інтервал оновлення графіка (мс)

# ─── Глобальний стан ─────────────────────────────────────────────────────────

detected_targets = deque(maxlen=5000)  # список задетектованих цілей
log_entries = deque(maxlen=MAX_LOG_ENTRIES)
ws_connected = False
ws_thread = None
packet_counter = 0


def add_log(message: str, level: str = "info") -> None:
    """Додає запис до логу з позначкою часу."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_entries.appendleft({
        "time": timestamp,
        "message": message,
        "level": level,
    })


def compute_distance_km(echo_time: float) -> float:
    """
    Обчислює відстань до цілі у кілометрах за часом поширення сигналу.

    Формула:  R = (c × t) / 2
    Де c — швидкість світла, t — час двостороннього шляху сигналу.
    """
    distance_m = (SPEED_OF_LIGHT * echo_time) / 2
    return distance_m / 1000


def classify_power(power: float) -> str:
    """
    Класифікує потужність відбитого сигналу.
    Повертає текстовий опис рівня сигналу.
    """
    if power >= 0.08:
        return "Сильний"
    elif power >= 0.04:
        return "Середній"
    else:
        return "Слабкий"


def power_to_color(power: float) -> str:
    """
    Перетворює значення потужності сигналу у колір
    для візуалізації на графіку (від зеленого до червоного).
    """
    clamped = max(0.0, min(1.0, power * 5))
    r = int(255 * min(1.0, clamped * 2))
    g = int(255 * max(0.0, 1.0 - clamped * 1.2))
    b = 30
    alpha = 0.5 + 0.5 * clamped
    return f"rgba({r},{g},{b},{alpha:.2f})"


def marker_size(power: float) -> float:
    """Визначає розмір маркера залежно від потужності."""
    return 6 + power * 80


# ─── WebSocket клієнт ────────────────────────────────────────────────────────

def on_ws_message(ws, message):
    """Обробник вхідних повідомлень від WebSocket."""
    global packet_counter
    try:
        data = json.loads(message)
        packet_counter += 1
        scan_angle = data.get("scanAngle", 0)
        echo_responses = data.get("echoResponses", [])
        now = time.time()

        for echo in echo_responses:
            t = echo.get("time", 0)
            power = echo.get("power", 0)
            distance_km = compute_distance_km(t)

            detected_targets.append({
                "angle": scan_angle,
                "distance": distance_km,
                "power": power,
                "power_class": classify_power(power),
                "timestamp": now,
            })

    except (json.JSONDecodeError, KeyError) as exc:
        add_log(f"Помилка розбору даних: {exc}", "error")


def on_ws_open(ws):
    """Обробник відкриття WebSocket з'єднання."""
    global ws_connected
    ws_connected = True
    add_log("Підключено до WebSocket радару", "success")


def on_ws_close(ws, close_status_code, close_msg):
    """Обробник закриття WebSocket з'єднання."""
    global ws_connected
    ws_connected = False
    add_log("З'єднання з радаром закрито", "warning")


def on_ws_error(ws, error):
    """Обробник помилок WebSocket."""
    add_log(f"WebSocket помилка: {error}", "error")


def start_websocket():
    """Запускає WebSocket клієнт у окремому потоці з автоперепідключенням."""
    global ws_thread

    def _run():
        while True:
            try:
                ws = websocket.WebSocketApp(
                    RADAR_WS_URL,
                    on_open=on_ws_open,
                    on_message=on_ws_message,
                    on_close=on_ws_close,
                    on_error=on_ws_error,
                )
                ws.run_forever()
            except Exception as exc:
                add_log(f"Помилка підключення: {exc}", "error")
            time.sleep(3)
            add_log("Спроба повторного підключення...", "info")

    ws_thread = threading.Thread(target=_run, daemon=True)
    ws_thread.start()


def update_radar_config(measurements: int, rotation_speed: int, target_speed: int) -> bool:
    """
    Оновлює параметри вимірювальної частини радару через REST API.
    Повертає True у разі успіху.
    """
    payload = {
        "measurementsPerRotation": measurements,
        "rotationSpeed": rotation_speed,
        "targetSpeed": target_speed,
    }
    try:
        resp = requests.put(RADAR_API_URL, json=payload, timeout=5)
        if resp.status_code == 200:
            add_log(
                f"Параметри оновлено: вимірювань={measurements}, "
                f"RPM={rotation_speed}, швидкість цілей={target_speed} км/год",
                "success",
            )
            return True
        else:
            add_log(f"Сервер повернув код {resp.status_code}", "error")
            return False
    except requests.RequestException as exc:
        add_log(f"Помилка API: {exc}", "error")
        return False


# ─── Побудова інтерфейсу Dash ────────────────────────────────────────────────

app = dash.Dash(
    __name__,
    title="Радар — Візуалізація цілей",
    update_title=None,
)

app.layout = html.Div(
    id="app-root",
    children=[
        # ─── Заголовок ───
        html.Header([
            html.H1("🛰️ Радарна система — Візуалізація цілей"),
            html.P(
                "Володимир Позняков  ·  IПЗ-4.02  ·  Лабораторна робота №2",
                className="subtitle",
            ),
        ], className="app-header"),

        # ─── Статус-бар ───
        html.Div([
            html.Div([
                html.Span(id="status-dot", className="status-dot"),
                html.Span(id="status-text", children="Очікування..."),
            ], className="status-left"),
            html.Div([
                html.Span("Пакетів: ", className="stat-label"),
                html.Span(id="packet-count", children="0", className="stat-value"),
                html.Span("  |  Цілей на екрані: ", className="stat-label"),
                html.Span(id="target-count", children="0", className="stat-value"),
            ], className="status-right"),
        ], className="status-bar"),

        # ─── Основний контент ───
        html.Div([
            # Графік
            html.Div([
                dcc.Graph(id="radar-plot", config={"displayModeBar": False}),
            ], className="chart-panel"),

            # Панель керування
            html.Div([
                # Параметри радару
                html.Div([
                    html.H3("⚙️ Параметри радару"),

                    html.Label("Вимірювань на оберт:"),
                    dcc.Input(
                        id="input-measurements",
                        type="number",
                        value=360,
                        min=1,
                        max=720,
                        className="param-input",
                    ),

                    html.Label("Швидкість обертання (RPM):"),
                    dcc.Input(
                        id="input-rotation",
                        type="number",
                        value=60,
                        min=1,
                        max=120,
                        className="param-input",
                    ),

                    html.Label("Швидкість цілей (км/год):"),
                    dcc.Input(
                        id="input-target-speed",
                        type="number",
                        value=100,
                        min=0,
                        max=2000,
                        className="param-input",
                    ),

                    html.Button(
                        "Застосувати",
                        id="btn-apply",
                        n_clicks=0,
                        className="btn-primary",
                    ),
                    html.Div(id="config-feedback", className="feedback-text"),
                ], className="ctrl-section"),

                # Таблиця інформації про останні цілі
                html.Div([
                    html.H3("📡 Останні цілі"),
                    html.Div(id="targets-table", className="targets-table-wrap"),
                ], className="ctrl-section"),

                # Логи
                html.Div([
                    html.H3("📋 Журнал подій"),
                    html.Div(id="log-panel", className="log-panel"),
                ], className="ctrl-section"),

            ], className="controls-panel"),
        ], className="main-grid"),

        # ─── Таймер автооновлення ───
        dcc.Interval(
            id="refresh-timer",
            interval=PLOT_UPDATE_INTERVAL_MS,
            n_intervals=0,
        ),
    ],
)


# ─── Коллбеки Dash ──────────────────────────────────────────────────────────

@app.callback(
    [
        Output("radar-plot", "figure"),
        Output("status-dot", "className"),
        Output("status-text", "children"),
        Output("packet-count", "children"),
        Output("target-count", "children"),
        Output("log-panel", "children"),
        Output("targets-table", "children"),
    ],
    Input("refresh-timer", "n_intervals"),
)
def update_dashboard(_n):
    """Головний коллбек — оновлює весь інтерфейс за таймером."""
    now = time.time()

    # Фільтрація актуальних цілей (видаляємо застарілі)
    active_targets = [
        t for t in detected_targets
        if now - t["timestamp"] < TARGET_LIFETIME_SEC
    ]

    # ─── Побудова полярного графіка ───
    if active_targets:
        angles = [t["angle"] for t in active_targets]
        distances = [t["distance"] for t in active_targets]
        powers = [t["power"] for t in active_targets]
        colors = [power_to_color(p) for p in powers]
        sizes = [marker_size(p) for p in powers]
        hover_texts = [
            f"Кут: {t['angle']:.1f}°<br>"
            f"Відстань: {t['distance']:.2f} км<br>"
            f"Потужність: {t['power']:.4f}<br>"
            f"Рівень: {t['power_class']}"
            for t in active_targets
        ]
    else:
        angles, distances, powers, colors, sizes, hover_texts = [], [], [], [], [], []

    fig = go.Figure()

    # Точки цілей
    fig.add_trace(go.Scatterpolar(
        r=distances,
        theta=angles,
        mode="markers",
        marker=dict(
            size=sizes,
            color=colors,
            line=dict(width=1, color="rgba(255,255,255,0.3)"),
        ),
        hovertext=hover_texts,
        hoverinfo="text",
        name="Цілі",
    ))

    # Шкала потужності (допоміжний невидимий трейс для colorbar)
    if powers:
        fig.add_trace(go.Scatterpolar(
            r=[None],
            theta=[None],
            mode="markers",
            marker=dict(
                size=0,
                color=[0],
                colorscale=[
                    [0.0, "rgba(30,200,30,0.6)"],
                    [0.3, "rgba(220,220,0,0.8)"],
                    [0.6, "rgba(255,140,0,0.9)"],
                    [1.0, "rgba(255,30,30,1.0)"],
                ],
                cmin=0,
                cmax=max(powers) if powers else 0.2,
                showscale=True,
                colorbar=dict(
                    title=dict(text="Потужність", font=dict(color="#c0e0ff")),
                    tickfont=dict(color="#c0e0ff"),
                    bgcolor="rgba(0,0,0,0.15)",
                    bordercolor="rgba(255,255,255,0.1)",
                    len=0.6,
                ),
            ),
            showlegend=False,
            hoverinfo="skip",
        ))

    fig.update_layout(
        polar=dict(
            bgcolor="rgba(5,15,35,0.85)",
            radialaxis=dict(
                visible=True,
                range=[0, 200],
                title=dict(text="Відстань (км)", font=dict(color="#7eb8e0")),
                gridcolor="rgba(100,180,255,0.15)",
                linecolor="rgba(100,180,255,0.25)",
                tickfont=dict(color="#7eb8e0"),
            ),
            angularaxis=dict(
                direction="clockwise",
                rotation=90,
                gridcolor="rgba(100,180,255,0.15)",
                linecolor="rgba(100,180,255,0.25)",
                tickfont=dict(color="#7eb8e0"),
            ),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=30, b=30, l=30, r=30),
        showlegend=False,
        height=620,
    )

    # ─── Статус з'єднання ───
    dot_class = "status-dot connected" if ws_connected else "status-dot"
    status_msg = "Підключено до радару" if ws_connected else "Немає з'єднання"

    # ─── Логи ───
    log_children = []
    for entry in list(log_entries)[:30]:
        css_class = f"log-line log-{entry['level']}"
        log_children.append(
            html.Div(f"[{entry['time']}]  {entry['message']}", className=css_class)
        )

    # ─── Таблиця останніх цілей ───
    recent = list(active_targets)[-8:] if active_targets else []
    if recent:
        rows = [html.Tr([
            html.Th("Кут (°)"),
            html.Th("Відстань (км)"),
            html.Th("Потужність"),
            html.Th("Рівень"),
        ])]
        for t in reversed(recent):
            rows.append(html.Tr([
                html.Td(f"{t['angle']:.1f}"),
                html.Td(f"{t['distance']:.2f}"),
                html.Td(f"{t['power']:.4f}"),
                html.Td(t["power_class"]),
            ]))
        table = html.Table(rows, className="info-table")
    else:
        table = html.P("Цілей не виявлено", className="no-data")

    return (
        fig,
        dot_class,
        status_msg,
        str(packet_counter),
        str(len(active_targets)),
        log_children,
        table,
    )


@app.callback(
    Output("config-feedback", "children"),
    Input("btn-apply", "n_clicks"),
    [
        State("input-measurements", "value"),
        State("input-rotation", "value"),
        State("input-target-speed", "value"),
    ],
    prevent_initial_call=True,
)
def apply_config(n_clicks, measurements, rotation, target_speed):
    """Надсилає нові параметри радару через REST API."""
    if not measurements or not rotation or target_speed is None:
        return "⚠️ Заповніть всі поля"

    ok = update_radar_config(int(measurements), int(rotation), int(target_speed))
    if ok:
        return "✅ Параметри успішно застосовано"
    else:
        return "❌ Помилка оновлення параметрів"


# ─── Точка входу ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    add_log("Запуск додатку радарної візуалізації...", "info")
    start_websocket()
    print("\n" + "=" * 60)
    print("  Радар — Візуалізація цілей")
    print("  Автор: Володимир Позняков  IПЗ-4.02")
    print("  Відкрийте http://127.0.0.1:8050 у браузері")
    print("=" * 60 + "\n")
    app.run(debug=False, host="0.0.0.0", port=8050)
```

**assets/style.css**
```css
/* ═══════════════════════════════════════════════════════════════════════════
   Радар — Стилі додатку візуалізації
   Автор: Володимир Позняков  IПЗ-4.02
   ═══════════════════════════════════════════════════════════════════════════ */

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg-primary: #0a0e1a;
    --bg-secondary: rgba(12, 22, 45, 0.92);
    --bg-card: rgba(15, 28, 55, 0.75);
    --bg-input: rgba(20, 40, 80, 0.5);
    --border-glow: rgba(60, 140, 255, 0.2);
    --text-primary: #e0ecff;
    --text-secondary: #8aa4cc;
    --text-muted: #5a7099;
    --accent-blue: #3d8bfd;
    --accent-cyan: #22d3ee;
    --accent-green: #34d399;
    --accent-red: #f87171;
    --accent-amber: #fbbf24;
    --radius-sm: 6px;
    --radius-md: 12px;
    --radius-lg: 18px;
    --shadow-card: 0 4px 24px rgba(0, 0, 0, 0.4), 0 0 60px rgba(50, 120, 255, 0.04);
    --font-main: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
}

*, *::before, *::after {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: var(--font-main);
    background: var(--bg-primary);
    background-image:
        radial-gradient(ellipse at 20% 50%, rgba(30, 70, 160, 0.12) 0%, transparent 60%),
        radial-gradient(ellipse at 80% 20%, rgba(20, 100, 180, 0.08) 0%, transparent 50%),
        radial-gradient(ellipse at 50% 90%, rgba(10, 50, 120, 0.1) 0%, transparent 50%);
    color: var(--text-primary);
    min-height: 100vh;
    line-height: 1.5;
}

#app-root {
    max-width: 1440px;
    margin: 0 auto;
    padding: 20px 24px 40px;
}

.app-header {
    text-align: center;
    margin-bottom: 24px;
    padding: 28px 20px 22px;
    background: var(--bg-card);
    border-radius: var(--radius-lg);
    border: 1px solid var(--border-glow);
    box-shadow: var(--shadow-card);
    position: relative;
    overflow: hidden;
}

.app-header::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, transparent, var(--accent-cyan), var(--accent-blue), transparent);
}

.app-header h1 {
    font-size: 2rem;
    font-weight: 700;
    background: linear-gradient(135deg, var(--accent-cyan), var(--accent-blue));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin-bottom: 6px;
}

.app-header .subtitle {
    font-size: 0.95rem;
    color: var(--text-secondary);
}

.status-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 20px;
    margin-bottom: 20px;
    background: var(--bg-card);
    border-radius: var(--radius-md);
    border: 1px solid var(--border-glow);
}

.status-left, .status-right {
    display: flex;
    align-items: center;
    gap: 10px;
}

.status-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
    background: var(--accent-red);
    box-shadow: 0 0 8px rgba(248, 113, 113, 0.5);
    animation: pulse-dot 2s ease-in-out infinite;
}

.status-dot.connected {
    background: var(--accent-green);
    box-shadow: 0 0 8px rgba(52, 211, 153, 0.5);
}

@keyframes pulse-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.45; }
}

.stat-label { color: var(--text-muted); font-size: 0.85rem; }
.stat-value { color: var(--accent-cyan); font-family: var(--font-mono); font-weight: 600; }

.main-grid {
    display: grid;
    grid-template-columns: 1fr 380px;
    gap: 20px;
    align-items: start;
}

.chart-panel {
    background: var(--bg-card);
    border-radius: var(--radius-lg);
    border: 1px solid var(--border-glow);
    box-shadow: var(--shadow-card);
    padding: 16px;
}

.controls-panel {
    display: flex;
    flex-direction: column;
    gap: 16px;
}

.ctrl-section {
    background: var(--bg-card);
    border-radius: var(--radius-md);
    border: 1px solid var(--border-glow);
    box-shadow: var(--shadow-card);
    padding: 20px;
}

.ctrl-section h3 {
    font-size: 1.05rem;
    color: var(--accent-cyan);
    margin-bottom: 16px;
    padding-bottom: 10px;
    border-bottom: 1px solid rgba(60, 140, 255, 0.12);
}

.ctrl-section label {
    display: block;
    font-size: 0.82rem;
    color: var(--text-secondary);
    margin-bottom: 4px;
    margin-top: 12px;
}

.param-input, .ctrl-section input[type="number"] {
    width: 100%;
    padding: 10px 14px;
    border: 1px solid rgba(60, 140, 255, 0.15);
    border-radius: var(--radius-sm);
    background: var(--bg-input);
    color: var(--text-primary);
    font-family: var(--font-mono);
    font-size: 0.92rem;
    outline: none;
}

.param-input:focus { border-color: var(--accent-blue); box-shadow: 0 0 0 3px rgba(61, 139, 253, 0.15); }

.btn-primary {
    display: block; width: 100%;
    padding: 12px 16px; margin-top: 18px;
    border: none; border-radius: var(--radius-sm);
    background: linear-gradient(135deg, var(--accent-blue), #6366f1);
    color: #fff; font-size: 0.92rem; font-weight: 600;
    cursor: pointer; transition: transform 0.15s, box-shadow 0.15s;
}
.btn-primary:hover { transform: translateY(-1px); box-shadow: 0 6px 20px rgba(61, 139, 253, 0.3); }

.feedback-text { margin-top: 10px; font-size: 0.85rem; color: var(--text-secondary); }

.info-table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
.info-table th { text-align: left; padding: 6px 8px; color: var(--text-muted); border-bottom: 1px solid rgba(60,140,255,0.15); text-transform: uppercase; letter-spacing: 0.5px; font-size: 0.78rem; }
.info-table td { padding: 5px 8px; color: var(--text-secondary); font-family: var(--font-mono); font-size: 0.8rem; border-bottom: 1px solid rgba(60,140,255,0.06); }

.log-panel { max-height: 180px; overflow-y: auto; }
.log-line { padding: 3px 0; font-family: var(--font-mono); font-size: 0.78rem; color: var(--text-muted); }
.log-success { color: var(--accent-green); }
.log-warning { color: var(--accent-amber); }
.log-error   { color: var(--accent-red); }

@media (max-width: 1024px) {
    .main-grid { grid-template-columns: 1fr; }
    .app-header h1 { font-size: 1.5rem; }
}
```

Висновок: Протягом виконання лабораторно-практичної роботи було розроблено додаток на мові Python з використанням фреймворку Dash та бібліотеки Plotly, який підключається до емулятора вимірювальної частини радару через WebSocket, обробляє ехо-сигнали, обчислює відстань до цілей та відображає їх на полярному графіку у реальному часі. Додаток також надає можливість зміни параметрів радару через REST API та включає таблицю останніх задетектованих цілей і журнал подій.
