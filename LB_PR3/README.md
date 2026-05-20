# Лабораторно-практична робота №3

## Позняков Володимир ІПЗ-4.02

## Тема: Візуалізація вимірювань GPS та визначення місцезнаходження об'єкта
## Мета: Створити програмний додаток на Python (Streamlit), що з'єднується з емульованою вимірювальною частиною GPS через WebSocket, обчислює координати об'єкта аналітичним та чисельним (scipy) методами трилатерації, та показує положення супутників і об'єкта на інтерактивній карті.

---

## Крок 0. Підготовка середовища

### Завантаження Docker-образу GPS-емулятора

Для початку необхідно отримати Docker-образ сервісу, що імітує роботу GPS-приймача:

```bash
docker pull iperekrestov/university:gps-emulation-service
```

![screen1.png](screen1.png)
#### Рис. 1 — Процес завантаження Docker-образу

### Запуск контейнера

Далі запускаємо контейнер з маппінгом порту 4001 (хост) → 4000 (контейнер):

```bash
docker run --name gps-emulator -p 4001:4000 iperekrestov/university:gps-emulation-service
```

![screen2](screen2.png)
#### Рис. 2 — Контейнер запущено, сервер очікує підключень

### Встановлення Python-залежностей

Проєкт використовує Streamlit, Plotly, scipy та інші бібліотеки. Встановлюємо залежності:

```bash
pip install -r requirements.txt
```

![screen3](screen3.png)
#### Рис. 3 — Встановлення необхідних пакетів

---

## Крок 1. Архітектура рішення

У цій роботі обрано **варіант «Все в одному на Python»** (варіант 6 із завдання). Весь додаток реалізовано одним скриптом `gps_app.py` із використанням фреймворку **Streamlit**:

- **Фоновий потік (threading)** — підключається до WebSocket-серверу емулятора (`ws://localhost:4001`) і в реальному часі збирає повідомлення від супутників;
- **Аналітичний метод** — реалізовано як пряме розв'язання системи лінійних рівнянь трилатерації (метод Крамера);
- **Чисельний метод** — мінімізація функції втрат через `scipy.optimize.minimize` (метод Нелдера-Міда);
- **Інтерфейс** — Streamlit автоматично рендерить сторінку з графіком Plotly, панеллю параметрів та метриками.

Запуск додатку:

```bash
streamlit run gps_app.py
```

---

## Крок 2. Візуалізація та робота додатку

### Головне вікно з графіком

Після запуску та підключення до емулятора додаток відображає на інтерактивному графіку Plotly:
- **Блакитні ромби** — позиції 3-х найближчих супутників із підписами;
- **Зелена зірка** — положення об'єкта за аналітичним методом;
- **Червоний хрест** — положення об'єкта за чисельним методом (scipy).

На бічній панелі зліва знаходяться поля для налаштування параметрів емуляції, кнопка оновлення та індикатор статусу WebSocket-з'єднання.

![screen4](screen4.png)
#### Рис. 4 — Основний інтерфейс додатку з візуалізацією супутників та об'єкта

### Зміна параметрів емуляції

Через бічну панель можна змінювати конфігурацію GPS-емулятора:
- **Розмір зони** (км) — масштаб простору емуляції;
- **Частота повідомлень** (Гц) — скільки разів на секунду супутник надсилає дані;
- **Швидкість супутників** (км/год) — як швидко рухаються супутники;
- **Швидкість об'єкта** (км/год) — швидкість руху приймача.

Параметри передаються на сервер через HTTP POST-запит, після чого графік автоматично оновлюється під нову зону.

![screen5](screen5.png)
#### Рис. 5 — Оновлення параметрів емуляції (збільшена зона до 400 км)

### Таблиця супутників та метрики

Під графіком відображаються:
- **Чотири метрики** — кількість супутників, координати за аналітичним методом, координати за чисельним методом та розбіжність (похибка) між ними;
- **Таблиця** з детальними даними про 3 супутники, що беруть участь у розрахунку: ID, координати X/Y, затримка сигналу та обчислена відстань.

![screen6](screen6.png)
#### Рис. 6 — Метрики розрахунків та таблиця супутникових даних

---

## Крок 3. Вихідний код програми

**gps_app.py**
```python
"""
GPS Візуалізатор — Лабораторно-практична робота №3
Автор: Позняков Володимир, ІПЗ-4.02

Додаток на базі Streamlit для візуалізації вимірювань GPS-емулятора.
Підключається до WebSocket-серверу емулятора, виконує розрахунок
положення об'єкта аналітичним та чисельним методами, відображає
результати на інтерактивному графіку Plotly.
"""

import json
import math
import threading
import time
from collections import OrderedDict

import numpy as np
import plotly.graph_objects as go
import requests
import streamlit as st
from scipy.optimize import minimize

# ============================================================
#  Константи
# ============================================================

# Швидкість поширення радіосигналу (км/с)
SIGNAL_SPEED_KM_S = 299_792.458

# URL емулятора для HTTP API та WebSocket
EMULATOR_HTTP = "http://localhost:4001"
EMULATOR_WS = "ws://localhost:4001"

# Максимальна кількість супутників, що зберігаються в буфері
MAX_SATELLITES = 50

# ============================================================
#  Фонове з'єднання з WebSocket (окремий потік)
# ============================================================

def _ws_listener(state: dict) -> None:
    """
    Фоновий потік, що підтримує з'єднання з WebSocket-сервером
    емулятора та оновлює спільний словник ``state`` при кожному
    новому повідомленні.
    """
    import websocket  # websocket-client

    while not state.get("stop", False):
        try:
            ws = websocket.WebSocket()
            ws.connect(EMULATOR_WS)
            state["connected"] = True

            while not state.get("stop", False):
                raw = ws.recv()
                if not raw:
                    break
                msg = json.loads(raw)
                # Зберігаємо останні дані для кожного супутника
                sats: OrderedDict = state.setdefault("satellites", OrderedDict())
                sats[msg["id"]] = msg
                # Обмежуємо розмір буфера
                while len(sats) > MAX_SATELLITES:
                    sats.popitem(last=False)
                state["last_update"] = time.time()

        except Exception:
            state["connected"] = False
            time.sleep(2)  # Повторне підключення через 2 с


def ensure_ws_thread(session_state) -> None:
    """Запускає WebSocket-потік, якщо він ще не працює."""
    if "ws_state" not in session_state:
        session_state.ws_state = {"connected": False, "satellites": OrderedDict()}
        t = threading.Thread(
            target=_ws_listener,
            args=(session_state.ws_state,),
            daemon=True,
        )
        t.start()
        session_state.ws_thread = t


# ============================================================
#  Розрахунок відстаней від супутників до об'єкта
# ============================================================

def compute_distances(satellites: list[dict]) -> list[float]:
    """
    Обчислює відстані від об'єкта до кожного супутника на основі
    різниці часу відправки та отримання повідомлення.

    Параметри:
        satellites — список словників з полями sentAt, receivedAt.

    Повертає:
        Список відстаней у кілометрах.
    """
    distances = []
    for sat in satellites:
        dt_sec = max(0, sat["receivedAt"] - sat["sentAt"]) / 1000.0
        distances.append(SIGNAL_SPEED_KM_S * dt_sec)
    return distances


# ============================================================
#  Аналітичний метод (трилатерація)
# ============================================================

def trilateration_analytical(
    satellites: list[dict],
    distances: list[float],
) -> tuple[float, float] | None:
    """
    Знаходить положення об'єкта методом розв'язання системи
    лінійних рівнянь, отриманої шляхом попарного віднімання
    рівнянь кіл.

    Потрібні щонайменше 3 супутники. Якщо визначник системи
    близький до нуля — повертає None.
    """
    if len(satellites) < 3:
        return None

    s1, s2, s3 = satellites[0], satellites[1], satellites[2]
    r1, r2, r3 = distances[0], distances[1], distances[2]

    # Формуємо систему 2-х лінійних рівнянь Ax = b
    a11 = 2.0 * (s2["x"] - s1["x"])
    a12 = 2.0 * (s2["y"] - s1["y"])
    b1 = (r1**2 - r2**2
          + s2["x"]**2 - s1["x"]**2
          + s2["y"]**2 - s1["y"]**2)

    a21 = 2.0 * (s3["x"] - s1["x"])
    a22 = 2.0 * (s3["y"] - s1["y"])
    b2 = (r1**2 - r3**2
          + s3["x"]**2 - s1["x"]**2
          + s3["y"]**2 - s1["y"]**2)

    det = a11 * a22 - a12 * a21
    if abs(det) < 1e-8:
        return None

    x = (b1 * a22 - a12 * b2) / det
    y = (a11 * b2 - b1 * a21) / det
    return (x, y)


# ============================================================
#  Чисельний метод (мінімізація через scipy)
# ============================================================

def trilateration_numerical(
    satellites: list[dict],
    distances: list[float],
) -> tuple[float, float] | None:
    """
    Знаходить положення об'єкта шляхом мінімізації функції
    сумарної квадратичної похибки між виміряними та обчисленими
    відстанями до супутників.

    Використовує scipy.optimize.minimize з методом Нелдера-Міда.
    """
    if len(satellites) < 3:
        return None

    coords = np.array([[s["x"], s["y"]] for s in satellites])
    dists = np.array(distances)

    # Функція втрат — сума квадратів різниць відстаней
    def loss(point: np.ndarray) -> float:
        estimated = np.sqrt(np.sum((coords - point) ** 2, axis=1))
        return float(np.sum((estimated - dists) ** 2))

    # Початкове наближення — центроїд супутників
    x0 = np.mean(coords, axis=0)

    result = minimize(loss, x0, method="Nelder-Mead",
                      options={"xatol": 1e-6, "fatol": 1e-6, "maxiter": 5000})
    return (float(result.x[0]), float(result.x[1]))


# ============================================================
#  Відправка конфігурації в емулятор через HTTP API
# ============================================================

def send_config(config: dict) -> bool:
    """
    Надсилає оновлені параметри емулятора через POST-запит.
    Повертає True у разі успіху.
    """
    try:
        resp = requests.post(
            f"{EMULATOR_HTTP}/config",
            json=config,
            timeout=5,
        )
        return resp.ok
    except requests.RequestException:
        return False


# ============================================================
#  Побудова графіка Plotly
# ============================================================

def build_chart(
    satellites: list[dict],
    analytical: tuple[float, float] | None,
    numerical: tuple[float, float] | None,
    zone_size: int,
) -> go.Figure:
    """
    Створює інтерактивний графік Plotly із позиціями супутників
    та обчисленим положенням об'єкта (обома методами).
    """
    half = zone_size / 2

    fig = go.Figure()

    # Супутники
    if satellites:
        fig.add_trace(go.Scatter(
            x=[s["x"] for s in satellites],
            y=[s["y"] for s in satellites],
            mode="markers+text",
            marker=dict(size=14, color="#00bcd4", symbol="diamond",
                        line=dict(width=1, color="white")),
            text=[f"S{i+1}" for i in range(len(satellites))],
            textposition="top center",
            textfont=dict(size=10, color="white"),
            name="Супутники",
        ))

    # Аналітичний результат
    if analytical:
        fig.add_trace(go.Scatter(
            x=[analytical[0]], y=[analytical[1]],
            mode="markers",
            marker=dict(size=18, color="#4caf50", symbol="star",
                        line=dict(width=2, color="white")),
            name="Об'єкт (аналітичний)",
        ))

    # Чисельний результат
    if numerical:
        fig.add_trace(go.Scatter(
            x=[numerical[0]], y=[numerical[1]],
            mode="markers",
            marker=dict(size=16, color="#ff5722", symbol="x",
                        line=dict(width=2, color="white")),
            name="Об'єкт (чисельний)",
        ))

    fig.update_layout(
        xaxis=dict(title="X (км)", range=[-half, half],
                   gridcolor="rgba(255,255,255,0.15)",
                   zerolinecolor="rgba(255,255,255,0.3)"),
        yaxis=dict(title="Y (км)", range=[-half, half],
                   gridcolor="rgba(255,255,255,0.15)",
                   zerolinecolor="rgba(255,255,255,0.3)"),
        plot_bgcolor="rgba(30, 30, 60, 0.85)",
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        legend=dict(
            bgcolor="rgba(30,30,60,0.7)",
            bordercolor="rgba(255,255,255,0.2)",
            borderwidth=1,
        ),
        height=620,
        margin=dict(l=50, r=20, t=30, b=50),
    )

    return fig


# ============================================================
#  Головний інтерфейс Streamlit
# ============================================================

def main() -> None:
    st.set_page_config(
        page_title="GPS Візуалізатор — Позняков В.",
        page_icon="🛰️",
        layout="wide",
    )

    # ---------- Кастомні стилі ----------
    st.markdown("""
    <style>
        .stApp {
            background: linear-gradient(160deg, #0f0c29, #302b63, #24243e);
        }
        section[data-testid="stSidebar"] {
            background: rgba(15, 12, 41, 0.92);
        }
        h1 { text-align: center; }
    </style>
    """, unsafe_allow_html=True)

    st.title("🛰️ GPS Візуалізатор — Визначення Координат")

    # Запуск фонового WebSocket-потоку
    ensure_ws_thread(st.session_state)
    ws_state = st.session_state.ws_state

    # =================== Бічна панель ===================
    with st.sidebar:
        st.header("⚙️ Параметри емуляції")

        zone_size = st.number_input(
            "Розмір зони (км)", value=200, step=50, min_value=50)
        msg_freq = st.number_input(
            "Частота повідомлень (Гц)", value=1, step=1, min_value=1)
        sat_speed = st.number_input(
            "Швидкість супутників (км/год)", value=100, step=10, min_value=1)
        obj_speed = st.number_input(
            "Швидкість об'єкта (км/год)", value=10, step=5, min_value=1)

        if st.button("📡 Застосувати параметри", use_container_width=True):
            ok = send_config({
                "emulationZoneSize": zone_size,
                "messageFrequency": msg_freq,
                "satelliteSpeed": sat_speed,
                "objectSpeed": obj_speed,
            })
            if ok:
                ws_state["satellites"] = OrderedDict()
                st.success("Параметри успішно оновлено!")
            else:
                st.error("Не вдалося надіслати параметри.")

        st.divider()

        # Індикатор підключення
        if ws_state.get("connected"):
            st.markdown("🟢 **Статус:** Підключено")
        else:
            st.markdown("🔴 **Статус:** Відключено")

        st.caption(f"WebSocket: `{EMULATOR_WS}`")

    # =================== Основна область ===================

    sats_dict: OrderedDict = ws_state.get("satellites", OrderedDict())
    sats_list = list(sats_dict.values())

    # Сортуємо за затримкою сигналу
    sats_sorted = sorted(
        sats_list,
        key=lambda s: s["receivedAt"] - s["sentAt"],
    )
    sats_for_calc = sats_sorted[:3]

    # Виконуємо розрахунки
    analytical_result = None
    numerical_result = None
    error_km = None

    if len(sats_for_calc) >= 3:
        dists = compute_distances(sats_for_calc)
        analytical_result = trilateration_analytical(sats_for_calc, dists)
        numerical_result = trilateration_numerical(sats_for_calc, dists)

        if analytical_result and numerical_result:
            error_km = math.hypot(
                analytical_result[0] - numerical_result[0],
                analytical_result[1] - numerical_result[1],
            )

    # ---------- Побудова графіка ----------
    chart = build_chart(
        sats_for_calc, analytical_result, numerical_result, zone_size)
    st.plotly_chart(chart, use_container_width=True)

    # ---------- Інформаційні метрики ----------
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Супутників", len(sats_list))
    with col2:
        if analytical_result:
            st.metric("Аналітичний метод",
                       f"({analytical_result[0]:.2f}, {analytical_result[1]:.2f})")
        else:
            st.metric("Аналітичний метод", "—")
    with col3:
        if numerical_result:
            st.metric("Чисельний метод",
                       f"({numerical_result[0]:.2f}, {numerical_result[1]:.2f})")
        else:
            st.metric("Чисельний метод", "—")
    with col4:
        if error_km is not None:
            st.metric("Похибка", f"{error_km:.3f} км")
        else:
            st.metric("Похибка", "—")

    # ---------- Таблиця супутників ----------
    if sats_for_calc:
        st.subheader("📋 Дані супутників, що використовуються для розрахунку")
        table_data = []
        for i, s in enumerate(sats_for_calc):
            dt_ms = s["receivedAt"] - s["sentAt"]
            dist = SIGNAL_SPEED_KM_S * max(0, dt_ms) / 1000.0
            table_data.append({
                "№": i + 1,
                "ID": s["id"][:8] + "…",
                "X (км)": round(s["x"], 2),
                "Y (км)": round(s["y"], 2),
                "Затримка (мс)": round(dt_ms, 3),
                "Відстань (км)": round(dist, 2),
            })
        st.dataframe(table_data, use_container_width=True, hide_index=True)

    # Автоматичне оновлення кожну секунду
    time.sleep(1)
    st.rerun()


if __name__ == "__main__":
    main()
```

**requirements.txt**
```
streamlit==1.45.1
websocket-client==1.8.0
plotly==6.1.2
scipy==1.15.3
requests==2.32.3
numpy==2.2.6
```

---

## Пояснення ключових алгоритмів

### Аналітичний метод

Маючи координати трьох супутників $(x_1, y_1)$, $(x_2, y_2)$, $(x_3, y_3)$ та відстані $r_1, r_2, r_3$, складаємо систему рівнянь кіл. Віднімаючи перше рівняння від другого та третього, отримуємо лінійну систему 2×2, яку розв'язуємо за правилом Крамера.

### Чисельний метод (scipy, Нелдер-Мід)

Формулюємо задачу як задачу безумовної оптимізації: знайти точку $(x, y)$, що мінімізує суму квадратів різниць між виміряними відстанями $r_i$ та евклідовими відстанями до супутників. Для мінімізації використовується симплекс-метод Нелдера-Міда з бібліотеки `scipy.optimize`.

---

## Висновок

У ході виконання лабораторно-практичної роботи №3 було створено повноцінний Python-додаток на базі Streamlit, який підключається через WebSocket до емулятора GPS-приймача. Реалізовано два методи визначення положення об'єкта — аналітичну трилатерацію та чисельну оптимізацію за допомогою scipy. Результати обох методів одночасно відображаються на інтерактивному графіку Plotly, що дозволяє візуально порівняти їх точність. Також реалізовано інтерфейс для динамічної зміни параметрів GPS-емулятора через HTTP API.

