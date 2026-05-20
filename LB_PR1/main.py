from dataclasses import dataclass
from math import sqrt, sin, cos, atan2, acos, pi
from time import perf_counter
from random import uniform, seed


# ========= Моделі точок у 2D =========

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


# ========= Моделі точок у 3D =========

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


# ========= Обчислення відстаней (2D) =========

def euclidean_2d(a: Point2D, b: Point2D) -> float:
    """Евклідова метрика на площині."""
    return sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2)


def polar_dist(a: Polar, b: Polar) -> float:
    """Відстань через полярні координати (закон косинусів)."""
    return sqrt(a.r ** 2 + b.r ** 2 - 2 * a.r * b.r * cos(b.phi - a.phi))


# ========= Обчислення відстаней (3D) =========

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


# ========= Перевірка коректності перетворень =========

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


# ========= Перевірка обчислення відстаней =========

def verify_distances():
    print()
    print(">>> Перевірка відстаней 2D <<<")
    a2 = Point2D(1.0, 1.0)
    b2 = Point2D(4.0, 5.0)
    print(f"  Евклідова:    {euclidean_2d(a2, b2):.6f}")

    pa = a2.to_polar()
    pb = b2.to_polar()
    print(f"  Полярна:      {polar_dist(pa, pb):.6f}")

    print()
    print(">>> Перевірка відстаней 3D <<<")
    a3 = Point3D(2.0, 3.0, 4.0)
    b3 = Point3D(5.0, 7.0, 9.0)
    print(f"  Евклідова:    {euclidean_3d(a3, b3):.6f}")

    sa = a3.to_spherical()
    sb = b3.to_spherical()
    print(f"  Хорда:        {chord_dist(sa, sb):.6f}")
    print(f"  Дуга:         {arc_dist(sa, sb):.6f}")


# ========= Бенчмарки =========

def bench_2d(n: int = 100_000):
    print(f"\n{'=' * 40}")
    print(f"  2D Бенчмарк  |  N = {n}")
    print(f"{'=' * 40}")

    seed(17)

    pairs_polar = [
        (Polar(uniform(0.5, 50.0), uniform(0, 2 * pi)),
         Polar(uniform(0.5, 50.0), uniform(0, 2 * pi)))
        for _ in range(n)
    ]

    pairs_cart = [(p.to_cartesian(), q.to_cartesian()) for p, q in pairs_polar]

    # --- Підхід A: полярний ---
    t0 = perf_counter()
    total = sum(polar_dist(p, q) for p, q in pairs_polar)
    t_polar = (perf_counter() - t0) * 1000

    # --- Підхід B: декартовий ---
    t0 = perf_counter()
    total = sum(euclidean_2d(c1, c2) for c1, c2 in pairs_cart)
    t_cart = (perf_counter() - t0) * 1000

    print(f"  Полярний (косинуси):  {t_polar:8.3f} мс")
    print(f"  Декартовий (sqrt):    {t_cart:8.3f} мс")
    print(f"  Прискорення:          {t_polar / t_cart:8.3f}x")


def bench_3d(n: int = 100_000):
    print(f"\n{'=' * 40}")
    print(f"  3D Бенчмарк  |  N = {n}")
    print(f"{'=' * 40}")

    seed(17)

    pairs_sph = []
    for _ in range(n):
        radius = uniform(1.0, 80.0)
        s1 = Spherical(radius, uniform(0, pi), uniform(0, 2 * pi))
        s2 = Spherical(radius, uniform(0, pi), uniform(0, 2 * pi))
        pairs_sph.append((s1, s2))

    pairs_cart = [(s.to_cartesian(), t.to_cartesian()) for s, t in pairs_sph]

    # --- Підхід A: хорда ---
    t0 = perf_counter()
    total = sum(chord_dist(s, t) for s, t in pairs_sph)
    t_chord = (perf_counter() - t0) * 1000

    # --- Підхід B: дуга ---
    t0 = perf_counter()
    total = sum(arc_dist(s, t) for s, t in pairs_sph)
    t_arc = (perf_counter() - t0) * 1000

    # --- Підхід C: евклідова ---
    t0 = perf_counter()
    total = sum(euclidean_3d(c1, c2) for c1, c2 in pairs_cart)
    t_euc = (perf_counter() - t0) * 1000

    print(f"  Хорда (сфер.):        {t_chord:8.3f} мс")
    print(f"  Дуга (сфер.):         {t_arc:8.3f} мс")
    print(f"  Евклідова (декарт.):  {t_euc:8.3f} мс")
    print(f"  Хорда/Евклід:         {t_chord / t_euc:8.3f}x")
    print(f"  Дуга/Евклід:          {t_arc / t_euc:8.3f}x")


# ========= Точка входу =========

if __name__ == "__main__":
    verify_conversions()
    verify_distances()
    bench_2d()
    bench_3d()
