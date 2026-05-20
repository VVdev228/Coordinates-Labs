import math
import random
import matplotlib.pyplot as plt
from shapely.geometry import Polygon

def create_random_polygon(vertex_count: int, avg_radius: float = 10.0, variation: float = 0.35) -> Polygon:
    """
    Створює випадковий полігон без самоперетинів.

    Принцип роботи:
    1. Генеруємо випадкові кутові значення в діапазоні від 0 до 2π.
    2. Впорядковуємо їх за зростанням.
    3. Для кожного кута обираємо випадкову відстань від центру.
    4. Переводимо полярні координати у декартові (x, y).

    Args:
        vertex_count (int): Бажана кількість вершин.
        avg_radius (float): Середня відстань від центру до вершини.
        variation (float): Ступінь відхилення радіуса (0.0 — правильна фігура, 1.0 — максимальний розкид).

    Returns:
        Polygon: Полігональний об'єкт Shapely.
    """

    # Формуємо впорядкований набір кутів
    angle_values = sorted([random.uniform(0, 2 * math.pi) for _ in range(vertex_count)])

    vertex_list = []
    for ang in angle_values:
        # Обчислюємо радіус із випадковим відхиленням: r = avg_radius * (1 ± variation)
        dist = avg_radius * (1 - variation * random.random())

        px = dist * math.cos(ang)
        py = dist * math.sin(ang)
        vertex_list.append((px, py))

    shape = Polygon(vertex_list)

    # Виправляємо можливі топологічні проблеми
    if not shape.is_valid:
        return shape.buffer(0)

    return shape

def draw_polygon(polygon: Polygon, save_path: str = None):
    """
    Відображає полігон на графіку. При вказаному save_path зберігає зображення у файл.
    """
    xs, ys = polygon.exterior.xy

    plt.figure(figsize=(6, 6))
    plt.plot(xs, ys, color='blue', linewidth=2, zorder=1)
    plt.fill(xs, ys, color='skyblue', alpha=0.3)
    plt.scatter(xs, ys, color='red', s=20, zorder=2) # Позначаємо вершини

    plt.title(f"Polygon (Vertices: {len(polygon.exterior.coords)-1})")
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.axis('equal')

    if save_path:
        plt.savefig(save_path)
        print(f"Графік збережено у файл: {save_path}")
        plt.close()
    else:
        plt.show()

# --- Перевірка працездатності ---
if __name__ == "__main__":
    random.seed(42) # Використовуємо фіксований seed для повторюваності
    try:
        sample_polygon = create_random_polygon(vertex_count=15, avg_radius=50)
        print(f"Площа тестового полігону (Shapely): {sample_polygon.area}")
        draw_polygon(sample_polygon)
    except Exception as err:
        print(f"Помилка: {err}")