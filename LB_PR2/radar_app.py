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
    # Нормалізація потужності (0..1) → колір (зелений → жовтий → червоний)
    clamped = max(0.0, min(1.0, power * 5))  # масштабуємо для кращої видимості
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
