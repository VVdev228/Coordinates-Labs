
import random
from shapely.geometry import Polygon, Point


def compute_area_gauss(poly: Polygon) -> float:
    """
    Визначення площі полігону через формулу Гауса (Shoelace).

    Використовується формула: S = 0.5 * |Σ(x_i * y_{i+1} - x_{i+1} * y_i)|

    Args:
        poly (Polygon): Полігон у форматі Shapely

    Returns:
        float: Обчислена площа
    """
    # Витягуємо список координат вершин
    vertices = list(poly.exterior.coords)
    total_vertices = len(vertices) - 1  # Останній елемент збігається з першим

    accumulated = 0.0

    # Ітеруємо через кожну пару послідовних вершин
    for idx in range(total_vertices):
        curr_x, curr_y = vertices[idx]
        next_x, next_y = vertices[idx + 1]

        # Обчислюємо перехресний добуток для поточної пари
        accumulated += (curr_x * next_y - next_x * curr_y)

    # Результат — модуль половини від накопиченої суми
    return abs(accumulated) * 0.5


def compute_area_monte_carlo(poly: Polygon, sample_size: int = 10000) -> float:
    """
    Наближене визначення площі полігону за допомогою методу Монте-Карло.

    Послідовність кроків:
    1. Знаходимо обмежувальний прямокутник (bounding box) полігону
    2. Випадково розкидаємо sample_size точок у межах цього прямокутника
    3. Рахуємо, яка частка з них опинилась всередині фігури
    4. Площа обчислюється як: (кількість_влучень / загальна_кількість) * площа_bbox

    Args:
        poly (Polygon): Полігон у форматі Shapely
        sample_size (int): Число випадкових точок для генерації

    Returns:
        float: Приблизне значення площі
    """
    # Визначаємо межі обмежувального прямокутника
    x_min, y_min, x_max, y_max = poly.bounds

    # Площа обмежувального прямокутника
    bbox_square = (x_max - x_min) * (y_max - y_min)

    # Підрахунок влучень у полігон
    hit_count = 0

    # Розкидаємо точки та перевіряємо кожну
    for _ in range(sample_size):
        # Генеруємо координати випадкової точки в межах bbox
        rand_x = random.uniform(x_min, x_max)
        rand_y = random.uniform(y_min, y_max)

        # Формуємо геометричний об'єкт точки
        test_point = Point(rand_x, rand_y)

        # Визначаємо, чи знаходиться точка всередині полігону
        if poly.contains(test_point):
            hit_count += 1

    # Площа обчислюється через співвідношення влучень
    hit_ratio = hit_count / sample_size
    approx_area = hit_ratio * bbox_square

    return approx_area


def compute_relative_error(measured: float, reference: float) -> float:
    """
    Обчислення відносної похибки (у відсотках).

    Формула: δ = |measured - reference| / reference * 100%

    Args:
        measured (float): Виміряне (приблизне) значення
        reference (float): Еталонне (точне) значення

    Returns:
        float: Відносна похибка у відсотках
    """
    if reference == 0:
        return 0.0

    deviation = abs(measured - reference) / reference * 100
    return deviation