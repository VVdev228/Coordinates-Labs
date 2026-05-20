# LB-PR-1-Pozniakov-Volodymyr
## Позняков Володимир IПЗ-4.02 Лабораторна-Практична робота № 1

## Тема: Програмні моделі систем координат
## Мета: Спроєктувати та реалізувати імутабельні програмні моделі для представлення точок у 2D та 3D системах координат. Реалізувати механізми перетворення між декартовою, полярною та сферичною системами координат з використанням статичних фабричних методів. Навчитись обчислювати відстані між точками, використовуючи різні математичні підходи. Провести аналіз продуктивності обчислень для різних представлень даних.


## 1. Проєктування та реалізація імутабельних моделей даних

#### 1) Створюємо незмінні (frozen) моделі даних за допомогою декоратора `@dataclass(frozen=True)`: Point2D(x, y), Polar(r, phi), Point3D(x, y, z) та Spherical(r, theta, phi):

```python
@dataclass(frozen=True)
class Point2D:
    """Точка у декартовій площині (незмінна)."""
    x: float
    y: float

    def to_polar(self) -> 'Polar':
        """Конвертація декартової точки в полярну."""
        r = sqrt(self.x ** 2 + self.y ** 2)
        phi = atan2(self.y, self.x)
        return Polar(r, phi)

    def __str__(self) -> str:
        return f"Point2D(x={self.x:.6f}, y={self.y:.6f})"
```
#### Лістинг 1 — Модель Point2D

```python
@dataclass(frozen=True)
class Polar:
    """Точка у полярній системі (незмінна)."""
    r: float
    phi: float

    def to_cartesian(self) -> Point2D:
        """Конвертація полярної точки в декартову."""
        return Point2D(self.r * cos(self.phi), self.r * sin(self.phi))

    def __str__(self) -> str:
        return f"Polar(r={self.r:.6f}, phi={self.phi:.6f} rad)"
```
#### Лістинг 2 — Модель Polar

```python
@dataclass(frozen=True)
class Point3D:
    """Точка у тривимірному декартовому просторі (незмінна)."""
    x: float
    y: float
    z: float

    def to_spherical(self) -> 'Spherical':
        """Конвертація декартової точки в сферичну."""
        r = sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)
        if r < 1e-12:
            return Spherical(0.0, 0.0, 0.0)
        theta = acos(self.z / r)
        phi = atan2(self.y, self.x)
        return Spherical(r, theta, phi)

    def __str__(self) -> str:
        return f"Point3D(x={self.x:.6f}, y={self.y:.6f}, z={self.z:.6f})"
```
#### Лістинг 3 — Модель Point3D

```python
@dataclass(frozen=True)
class Spherical:
    """Точка у сферичній системі координат (незмінна)."""
    r: float
    theta: float   # полярний кут
    phi: float      # азимутальний кут

    def to_cartesian(self) -> Point3D:
        """Конвертація сферичної точки в декартову."""
        x = self.r * sin(self.theta) * cos(self.phi)
        y = self.r * sin(self.theta) * sin(self.phi)
        z = self.r * cos(self.theta)
        return Point3D(x, y, z)

    def __str__(self) -> str:
        return f"Spherical(r={self.r:.6f}, theta={self.theta:.6f}, phi={self.phi:.6f} rad)"
```
#### Лістинг 4 — Модель Spherical

#### 2) Методи перетворення реалізовані як інстанс-методи кожного класу. Кожна точка сама знає, як перетворити себе в іншу систему координат:

```python
# 2D: Point2D -> Polar
def to_polar(self) -> 'Polar':
    r = sqrt(self.x ** 2 + self.y ** 2)
    phi = atan2(self.y, self.x)
    return Polar(r, phi)

# 2D: Polar -> Point2D
def to_cartesian(self) -> Point2D:
    return Point2D(self.r * cos(self.phi), self.r * sin(self.phi))
```
#### Лістинг 5 — Перетворення між полярною та декартовою (2D)

```python
# 3D: Point3D -> Spherical
def to_spherical(self) -> 'Spherical':
    r = sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)
    if r < 1e-12:
        return Spherical(0.0, 0.0, 0.0)
    theta = acos(self.z / r)
    phi = atan2(self.y, self.x)
    return Spherical(r, theta, phi)

# 3D: Spherical -> Point3D
def to_cartesian(self) -> Point3D:
    x = self.r * sin(self.theta) * cos(self.phi)
    y = self.r * sin(self.theta) * sin(self.phi)
    z = self.r * cos(self.theta)
    return Point3D(x, y, z)
```
#### Лістинг 6 — Перетворення між сферичною та декартовою (3D)

#### 3) Перевіряємо коректність перетворень: виконуємо пряме та зворотне перетворення і переконуємось, що координати зберігаються:

```python
def verify_conversions():
    print(">>> Тест конвертації 2D <<<")
    original = Point2D(5.0, 12.0)
    print(f"  Початкова:   {original}")

    polar = original.to_polar()
    print(f"  -> Полярна:  {polar}")

    restored = polar.to_cartesian()
    print(f"  -> Назад:    {restored}")

    print()
    print(">>> Тест конвертації 3D <<<")
    orig3 = Point3D(1.0, 2.0, 3.0)
    print(f"  Початкова:   {orig3}")

    sph = orig3.to_spherical()
    print(f"  -> Сферична: {sph}")

    back3 = sph.to_cartesian()
    print(f"  -> Назад:    {back3}")
```
#### Лістинг 7 — Тестування перетворень

```
>>> Тест конвертації 2D <<<
  Початкова:   Point2D(x=5.000000, y=12.000000)
  -> Полярна:  Polar(r=13.000000, phi=1.176005 rad)
  -> Назад:    Point2D(x=5.000000, y=12.000000)

>>> Тест конвертації 3D <<<
  Початкова:   Point3D(x=1.000000, y=2.000000, z=3.000000)
  -> Сферична: Spherical(r=3.741657, theta=0.640522, phi=1.107149 rad)
  -> Назад:    Point3D(x=1.000000, y=2.000000, z=3.000000)
```
#### Вивід 1 — Результат: координати збігаються

## 2. Реалізація обчислення відстаней

#### Реалізуємо набір функцій для обчислення відстаней: euclidean_2d, polar_dist для двовимірного випадку та euclidean_3d, chord_dist, arc_dist для тривимірного:

```python
def euclidean_2d(a: Point2D, b: Point2D) -> float:
    """Евклідова метрика на площині."""
    return sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2)

def polar_dist(a: Polar, b: Polar) -> float:
    """Відстань через полярні координати (закон косинусів)."""
    return sqrt(a.r ** 2 + b.r ** 2 - 2 * a.r * b.r * cos(b.phi - a.phi))
```
#### Лістинг 8 — Функції euclidean_2d та polar_dist

```python
def euclidean_3d(a: Point3D, b: Point3D) -> float:
    """Евклідова метрика у просторі."""
    return sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2 + (b.z - a.z) ** 2)

def chord_dist(a: Spherical, b: Spherical) -> float:
    """Пряма хордова відстань між сферичними точками."""
    dot = (sin(a.theta) * sin(b.theta) * cos(a.phi - b.phi)
           + cos(a.theta) * cos(b.theta))
    val = a.r ** 2 + b.r ** 2 - 2 * a.r * b.r * dot
    return sqrt(max(val, 0.0))

def arc_dist(a: Spherical, b: Spherical) -> float:
    """Дугова відстань між сферичними точками."""
    dot = (sin(a.theta) * sin(b.theta) * cos(a.phi - b.phi)
           + cos(a.theta) * cos(b.theta))
    dot = max(-1.0, min(1.0, dot))
    return a.r * acos(dot)
```
#### Лістинг 9 — Функції euclidean_3d, chord_dist та arc_dist

```
>>> Перевірка відстаней 2D <<<
  Евклідова:    5.000000
  Полярна:      5.000000

>>> Перевірка відстаней 3D <<<
  Евклідова:    7.071068
  Хорда:        7.071068
  Дуга:         0.196792
```
#### Вивід 2 — Результати обчислень відстаней

## 3. Аналіз продуктивності (Бенчмаркінг)

## 2Д Бенчмаркінг:

#### 1) Підготовка даних: генеруємо масив зі 100 000 пар випадкових полярних точок та створюємо паралельний масив декартових точок шляхом конвертації:

```python
def bench_2d(n: int = 100_000):
    seed(17)

    pairs_polar = [
        (Polar(uniform(0.5, 50.0), uniform(0, 2 * pi)),
         Polar(uniform(0.5, 50.0), uniform(0, 2 * pi)))
        for _ in range(n)
    ]

    pairs_cart = [(p.to_cartesian(), q.to_cartesian()) for p, q in pairs_polar]
```
#### Лістинг 10 — Генерація масивів точок для 2D бенчмарку

#### 2) Заміряємо час: Підхід A — обчислення відстаней через полярну формулу (закон косинусів), Підхід B — через евклідову формулу:

```python
    # Підхід A: полярний
    t0 = perf_counter()
    total = sum(polar_dist(p, q) for p, q in pairs_polar)
    t_polar = (perf_counter() - t0) * 1000

    # Підхід B: декартовий
    t0 = perf_counter()
    total = sum(euclidean_2d(c1, c2) for c1, c2 in pairs_cart)
    t_cart = (perf_counter() - t0) * 1000
```
#### Лістинг 11 — Вимірювання часу для підходів A та B

```
========================================
  2D Бенчмарк  |  N = 100000
========================================
  Полярний (косинуси):    20.518 мс
  Декартовий (sqrt):      17.020 мс
  Прискорення:             1.205x
```
#### Вивід 3 — Результати 2D бенчмарку

## 3Д Бенчмаркінг:

#### 1) Підготовка даних: генеруємо масив зі 100 000 пар випадкових сферичних точок та відповідний масив декартових точок:

```python
def bench_3d(n: int = 100_000):
    seed(17)

    pairs_sph = []
    for _ in range(n):
        radius = uniform(1.0, 80.0)
        s1 = Spherical(radius, uniform(0, pi), uniform(0, 2 * pi))
        s2 = Spherical(radius, uniform(0, pi), uniform(0, 2 * pi))
        pairs_sph.append((s1, s2))

    pairs_cart = [(s.to_cartesian(), t.to_cartesian()) for s, t in pairs_sph]
```
#### Лістинг 12 — Генерація масивів точок для 3D бенчмарку

#### 2) Заміряємо час: Підхід A — хордова відстань, Підхід B — дугова відстань, Підхід C — евклідова метрика:

```python
    # Підхід A: хорда
    t0 = perf_counter()
    total = sum(chord_dist(s, t) for s, t in pairs_sph)
    t_chord = (perf_counter() - t0) * 1000

    # Підхід B: дуга
    t0 = perf_counter()
    total = sum(arc_dist(s, t) for s, t in pairs_sph)
    t_arc = (perf_counter() - t0) * 1000

    # Підхід C: евклідова
    t0 = perf_counter()
    total = sum(euclidean_3d(c1, c2) for c1, c2 in pairs_cart)
    t_euc = (perf_counter() - t0) * 1000
```
#### Лістинг 13 — Вимірювання часу для підходів A, B та C

```
========================================
  3D Бенчмарк  |  N = 100000
========================================
  Хорда (сфер.):          40.175 мс
  Дуга (сфер.):           33.315 мс
  Евклідова (декарт.):    23.154 мс
  Хорда/Евклід:            1.735x
  Дуга/Евклід:             1.439x
```
#### Вивід 4 — Результати 3D бенчмарку

## Висновок
У ході лабораторно-практичної роботи було спроєктовано та реалізовано мовою Python незмінні моделі точок у декартовій, полярній та сферичній системах координат із застосуванням декоратора `@dataclass(frozen=True)`. Кожен клас містить метод конвертації в іншу систему. Реалізовано п'ять функцій обчислення відстаней. Бенчмаркінг на 100 000 пар точок підтвердив, що декартові обчислення виконуються швидше за полярні та сферичні завдяки відсутності тригонометричних викликів.
