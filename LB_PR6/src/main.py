import random
import time
import os
import matplotlib.pyplot as plt
from generators import create_random_polygon, draw_polygon
from algorithms import compute_area_gauss, compute_area_monte_carlo, compute_relative_error


def step_1_create_polygons():
    """
    Крок 1: Формування та візуалізація полігонів із різною кількістю вершин
    """
    print("=" * 60)
    print("КРОК 1: Формування та візуалізація тестових полігонів")
    print("=" * 60)

    # Створюємо директорію для графіків за потреби
    os.makedirs('images', exist_ok=True)

    # Задаємо seed для повторюваності експерименту
    random.seed(42)

    # Формуємо полігони з різною кількістю вершин
    sizes = [10, 50, 100]

    for num in sizes:
        print(f"\nСтворення полігону з {num} вершинами...")
        shape = create_random_polygon(vertex_count=num, avg_radius=50)

        # Зберігаємо візуалізацію
        output_path = f'images/polygon_{num}_vertices.png'
        draw_polygon(shape, output_path)

        # Виводимо площу, обчислену через Shapely
        print(f"  Площа за Shapely: {shape.area:.2f}")


def step_2_verify_algorithms():
    """
    Крок 2: Перевірка коректності реалізованих алгоритмів
    """
    print("\n" + "=" * 60)
    print("КРОК 2: Перевірка алгоритмів обчислення площі")
    print("=" * 60)

    random.seed(42)
    sample_shape = create_random_polygon(vertex_count=50, avg_radius=50)

    # Площа через Shapely — використовується як еталон
    reference_area = sample_shape.area

    # Обчислення за формулою Гауса
    gauss_value = compute_area_gauss(sample_shape)
    gauss_deviation = compute_relative_error(gauss_value, reference_area)

    # Обчислення методом Монте-Карло (10000 випадкових точок)
    mc_value = compute_area_monte_carlo(sample_shape, sample_size=10000)
    mc_deviation = compute_relative_error(mc_value, reference_area)

    print(f"\nОбчислення для полігону з 50 вершинами:")
    print(f"  Shapely (еталон):     {reference_area:.2f}")
    print(f"  Формула Гауса:       {gauss_value:.2f} (відхилення: {gauss_deviation:.4f}%)")
    print(f"  Монте-Карло:          {mc_value:.2f} (відхилення: {mc_deviation:.2f}%)")


def step_3_accuracy_analysis():
    """
    Крок 3: Вивчення точності методу Монте-Карло
    """
    print("\n" + "=" * 60)
    print("КРОК 3: Вивчення точності методу Монте-Карло")
    print("=" * 60)

    random.seed(42)
    sample_shape = create_random_polygon(vertex_count=50, avg_radius=50)
    reference_area = sample_shape.area

    # Набір значень кількості випадкових точок
    sample_sizes = [100, 500, 1000, 5000, 10000, 50000, 100000]
    deviation_list = []

    print(f"\nЕталонна площа (Shapely): {reference_area:.2f}\n")
    print(f"{'Точок':<20} {'Визначена площа':<20} {'Похибка (%)':<15}")
    print("-" * 55)

    for count in sample_sizes:
        mc_result = compute_area_monte_carlo(sample_shape, count)
        err = compute_relative_error(mc_result, reference_area)
        deviation_list.append(err)

        print(f"{count:<20} {mc_result:<20.2f} {err:<15.4f}")

    # Формуємо графік залежності похибки від числа точок
    plt.figure(figsize=(10, 6))
    plt.plot(sample_sizes, deviation_list, marker='o', linewidth=2, markersize=8, color='#2E86AB')
    plt.xscale('log')
    plt.xlabel('Число випадкових точок (логарифмічна шкала)', fontsize=12)
    plt.ylabel('Відносна похибка (%)', fontsize=12)
    plt.title('Залежність похибки Монте-Карло від кількості згенерованих точок', fontsize=14)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('images/error_plot.png', dpi=150)
    print("\nГрафік збережено: images/error_plot.png")
    plt.close()


def step_4_performance_test():
    """
    Крок 4: Порівняльний аналіз швидкодії (Benchmark)
    """
    print("\n" + "=" * 60)
    print("КРОК 4: Порівняльний аналіз швидкодії")
    print("=" * 60)

    complexity_levels = [10, 50, 100, 1000]
    timing_data = {
        'vertices': [],
        'shapely': [],
        'gauss': [],
        'monte_carlo': []
    }

    print(f"\n{'Вершини':<12} {'Shapely (с)':<15} {'Гаус (с)':<15} {'Монте-Карло (с)':<20}")
    print("-" * 62)

    for n_verts in complexity_levels:
        random.seed(42)
        shape = create_random_polygon(vertex_count=n_verts, avg_radius=50)

        timing_data['vertices'].append(n_verts)

        # Замір часу для Shapely (усереднення по 100 запускам)
        t_start = time.time()
        for _ in range(100):
            _ = shape.area
        t_shapely = (time.time() - t_start) / 100
        timing_data['shapely'].append(t_shapely)

        # Замір часу для формули Гауса (100 запусків)
        t_start = time.time()
        for _ in range(100):
            _ = compute_area_gauss(shape)
        t_gauss = (time.time() - t_start) / 100
        timing_data['gauss'].append(t_gauss)

        # Замір часу для Монте-Карло (одиничний запуск через його повільність)
        t_start = time.time()
        _ = compute_area_monte_carlo(shape, sample_size=10000)
        t_mc = time.time() - t_start
        timing_data['monte_carlo'].append(t_mc)

        print(f"{n_verts:<12} {t_shapely:<15.6f} {t_gauss:<15.6f} {t_mc:<20.6f}")

    # Формуємо графік порівняння швидкодії
    plt.figure(figsize=(10, 6))
    plt.plot(timing_data['vertices'], timing_data['shapely'], marker='o', label='Shapely', linewidth=2)
    plt.plot(timing_data['vertices'], timing_data['gauss'], marker='s', label='Гаус', linewidth=2)
    plt.plot(timing_data['vertices'], timing_data['monte_carlo'], marker='^', label='Монте-Карло', linewidth=2)

    plt.xlabel('Число вершин полігону', fontsize=12)
    plt.ylabel('Тривалість обчислення (секунди)', fontsize=12)
    plt.title('Порівняння швидкодії алгоритмів визначення площі', fontsize=14)
    plt.legend(fontsize=11)
    plt.grid(True, alpha=0.3)
    plt.yscale('log')  # Логарифмічний масштаб для наочності
    plt.tight_layout()
    plt.savefig('images/time_benchmark.png', dpi=150)
    print("\nГрафік збережено: images/time_benchmark.png")
    plt.close()


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("ЛАБОРАТОРНА РОБОТА: Визначення площі полігонів")
    print("Алгоритмічні та евристичні підходи")
    print("=" * 60)

    # Послідовно виконуємо усі кроки
    step_1_create_polygons()
    step_2_verify_algorithms()
    step_3_accuracy_analysis()
    step_4_performance_test()

    print("\n" + "=" * 60)
    print("УСІ КРОКИ ВИКОНАНО УСПІШНО!")
    print("Графіки та результати збережено у папці 'images/'")
    print("=" * 60 + "\n")