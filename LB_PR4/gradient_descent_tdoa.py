#!/usr/bin/env python3
"""
Лабораторно-практичне заняття №4
Дослідження методу Градієнтного Спуску (ГС) для розв'язання задачі мультилатерації (TDoA)
методом Найменших Квадратів (МНК).

Автор: Позняков Владимир, ІПЗ-4.02
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')
import os

# Швидкість світла (м/с)
SPEED_OF_LIGHT = 299_792_458.0

# --- Допоміжні функції ---

def generate_tdoa_measurements(base_stations, true_position, noise_level):
    """
    Генерує виміряні значення TDoA з урахуванням шуму.
    Повертає масив TDoA в секундах (відносно першої станції).
    """
    n_stations = len(base_stations)
    distances = np.array([
        np.sqrt((true_position[0] - bs[0])**2 + (true_position[1] - bs[1])**2)
        for bs in base_stations
    ])
    # TDoA відносно першої станції
    tdoa_ideal = (distances[1:] - distances[0]) / SPEED_OF_LIGHT
    # Додаємо гаусів шум
    noise = np.random.normal(0, noise_level, size=tdoa_ideal.shape) if noise_level > 0 else np.zeros_like(tdoa_ideal)
    tdoa_measured = tdoa_ideal + noise
    return tdoa_measured, tdoa_ideal


def loss_function(position, base_stations, tdoa_measured):
    """
    Функція втрат (МНК): сума квадратів різниць між
    обчисленими та виміряними TDoA, переведена в метри.
    """
    x, y = position
    n_stations = len(base_stations)
    distances = np.array([
        np.sqrt((x - bs[0])**2 + (y - bs[1])**2)
        for bs in base_stations
    ])
    # Обчислені TDoA
    tdoa_calc = (distances[1:] - distances[0]) / SPEED_OF_LIGHT
    # Різниці TDoA (в секундах) переводимо в метри
    residuals = (tdoa_calc - tdoa_measured) * SPEED_OF_LIGHT
    loss = np.sum(residuals**2)
    return loss


def compute_gradient(position, base_stations, tdoa_measured, delta=1.0):
    """
    Обчислює числовий градієнт функції втрат методом центральних різниць.
    """
    grad = np.zeros(2)
    for i in range(2):
        pos_plus = position.copy()
        pos_minus = position.copy()
        pos_plus[i] += delta
        pos_minus[i] -= delta
        grad[i] = (loss_function(pos_plus, base_stations, tdoa_measured) -
                    loss_function(pos_minus, base_stations, tdoa_measured)) / (2.0 * delta)
    return grad


def gradient_descent_optimizer(base_stations, tdoa_measured, initial_guess,
                                learning_rate, max_iterations, tolerance):
    """
    Реалізація градієнтного спуску для мінімізації функції втрат TDoA.
    Повертає: найдену позицію, історію loss, історію позицій,
              історію величин градієнта, історію delta_loss.
    """
    position = np.array(initial_guess, dtype=float)
    loss_history = []
    position_history = [position.copy()]
    gradient_magnitude_history = []
    delta_loss_history = []

    current_loss = loss_function(position, base_stations, tdoa_measured)
    loss_history.append(current_loss)

    for i in range(max_iterations):
        grad = compute_gradient(position, base_stations, tdoa_measured)
        grad_mag = np.linalg.norm(grad)
        gradient_magnitude_history.append(grad_mag)

        # Нормалізуємо градієнт для стабільності
        if grad_mag > 0:
            grad_normalized = grad / grad_mag
        else:
            grad_normalized = grad

        # Крок градієнтного спуску
        position = position - learning_rate * grad_normalized * grad_mag

        new_loss = loss_function(position, base_stations, tdoa_measured)
        delta = abs(current_loss - new_loss)
        delta_loss_history.append(delta)

        loss_history.append(new_loss)
        position_history.append(position.copy())

        # Перевірка умови зупинки
        if delta < tolerance and i > 0:
            break

        current_loss = new_loss

    return position, loss_history, position_history, gradient_magnitude_history, delta_loss_history


def plot_results(base_stations, true_position, initial_guess, found_position,
                 loss_history, position_history, gradient_magnitude_history,
                 delta_loss_history, experiment_name, save_path):
    """
    Будує 4 графіки для аналізу результатів оптимізації.
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 11))
    fig.suptitle(f'{experiment_name}', fontsize=14, fontweight='bold')

    # --- Графік 1: 2D шлях оптимізації ---
    ax1 = axes[0, 0]
    positions = np.array(position_history)
    bs = np.array(base_stations)

    ax1.plot(bs[:, 0], bs[:, 1], 'r^', markersize=12, label='Базові станції', zorder=5)
    ax1.plot(true_position[0], true_position[1], 'g*', markersize=18, label='Справжня позиція', zorder=5)
    ax1.plot(initial_guess[0], initial_guess[1], 'bs', markersize=10, label='Початкове припущення', zorder=5)
    ax1.plot(found_position[0], found_position[1], 'mo', markersize=10, label='Знайдена позиція', zorder=5)

    if len(positions) > 1:
        ax1.plot(positions[:, 0], positions[:, 1], 'b-', alpha=0.5, linewidth=0.8)
        # Позначаємо деякі точки шляху
        step = max(1, len(positions) // 20)
        ax1.plot(positions[::step, 0], positions[::step, 1], 'b.', markersize=3, alpha=0.5)

    ax1.set_xlabel('X (м)')
    ax1.set_ylabel('Y (м)')
    ax1.set_title('2D Шлях оптимізації')
    ax1.legend(fontsize=8, loc='best')
    ax1.grid(True, alpha=0.3)
    ax1.set_aspect('equal', adjustable='datalim')

    # --- Графік 2: Крива навчання (Loss) ---
    ax2 = axes[0, 1]
    ax2.semilogy(loss_history, 'b-', linewidth=1.2)
    ax2.set_xlabel('Ітерація')
    ax2.set_ylabel('Loss (м²)')
    ax2.set_title('Крива навчання (Loss)')
    ax2.grid(True, alpha=0.3)

    # --- Графік 3: Величина градієнта ---
    ax3 = axes[1, 0]
    if gradient_magnitude_history:
        ax3.semilogy(gradient_magnitude_history, 'r-', linewidth=1.0)
    ax3.set_xlabel('Ітерація')
    ax3.set_ylabel('|∇L|')
    ax3.set_title('Величина градієнта')
    ax3.grid(True, alpha=0.3)

    # --- Графік 4: Delta Loss ---
    ax4 = axes[1, 1]
    if delta_loss_history:
        ax4.semilogy(delta_loss_history, 'g-', linewidth=1.0)
    ax4.set_xlabel('Ітерація')
    ax4.set_ylabel('ΔLoss')
    ax4.set_title('Delta Loss (зміна Loss за ітерацію)')
    ax4.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"  → Графік збережено: {save_path}")


def run_experiment(name, base_stations, true_position, noise_level, learning_rate,
                   initial_guess, max_iterations, tolerance, save_path):
    """
    Запускає повний експеримент і виводить результати.
    """
    print(f"\n{'='*70}")
    print(f"  ЕКСПЕРИМЕНТ: {name}")
    print(f"{'='*70}")
    print(f"  TRUE_POSITION  = {true_position}")
    print(f"  NOISE_LEVEL    = {noise_level}")
    print(f"  LEARNING_RATE  = {learning_rate}")
    print(f"  INITIAL_GUESS  = {initial_guess}")
    print(f"  MAX_ITERATIONS = {max_iterations}")
    print(f"  TOLERANCE      = {tolerance}")

    np.random.seed(42)

    tdoa_measured, tdoa_ideal = generate_tdoa_measurements(base_stations, true_position, noise_level)

    noise_meters = noise_level * SPEED_OF_LIGHT
    print(f"\n  Шум TDoA: {noise_level:.1e} с = {noise_meters:.2f} м")

    found_pos, loss_hist, pos_hist, grad_hist, dloss_hist = gradient_descent_optimizer(
        base_stations, tdoa_measured, initial_guess,
        learning_rate, max_iterations, tolerance
    )

    error = np.sqrt((found_pos[0] - true_position[0])**2 + (found_pos[1] - true_position[1])**2)
    n_iters = len(loss_hist) - 1

    print(f"\n  РЕЗУЛЬТАТИ:")
    print(f"  Знайдена позиція: [{found_pos[0]:.2f}, {found_pos[1]:.2f}]")
    print(f"  Справжня позиція: {true_position}")
    print(f"  Похибка позиціонування: {error:.2f} м")
    print(f"  Фінальний Loss: {loss_hist[-1]:.6e}")
    print(f"  Кількість ітерацій: {n_iters}")

    plot_results(base_stations, true_position, initial_guess, found_pos,
                 loss_hist, pos_hist, grad_hist, dloss_hist, name, save_path)

    return {
        'found_pos': found_pos,
        'error': error,
        'final_loss': loss_hist[-1],
        'iterations': n_iters,
        'noise_meters': noise_meters
    }


# ============================================================
# ГОЛОВНА ПРОГРАМА
# ============================================================
if __name__ == "__main__":
    # Базові станції (трикутник)
    BASE_STATIONS = [
        [0, 0],
        [100000, 0],
        [50000, 86603]
    ]

    output_dir = os.path.dirname(os.path.abspath(__file__))
    img_dir = os.path.join(output_dir, "img")
    os.makedirs(img_dir, exist_ok=True)

    # ============================================================
    # ЗАВДАННЯ 1: Контрольний запуск ("Ідеальний світ")
    # ============================================================
    res1 = run_experiment(
        name="Завдання 1: Контрольний запуск (Ідеальний світ)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=0,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp1_ideal.png")
    )

    # ============================================================
    # ЗАВДАННЯ 2: Дослідження learning_rate
    # ============================================================
    # 2a: Розбіжність (LR = 2.0)
    res2a = run_experiment(
        name="Завдання 2a: Розбіжність (LR=2.0)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=2.0,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp2a_divergence.png")
    )

    # 2b: Стагнація (LR = 1e-5)
    res2b = run_experiment(
        name="Завдання 2b: Стагнація (LR=1e-5)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=1e-5,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp2b_stagnation.png")
    )

    # 2c: Оптимальний (LR = 0.01)
    res2c = run_experiment(
        name="Завдання 2c: Оптимальний (LR=0.01)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp2c_optimal.png")
    )

    # ============================================================
    # ЗАВДАННЯ 3: Дослідження NOISE_LEVEL
    # ============================================================
    # 3a: Високоточний (1e-9)
    res3a = run_experiment(
        name="Завдання 3a: Високоточний (NOISE=1e-9)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-9,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp3a_lownoise.png")
    )

    # 3b: Реалістичний (1e-6)
    res3b = run_experiment(
        name="Завдання 3b: Реалістичний (NOISE=1e-6)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp3b_realistic.png")
    )

    # 3c: Зламаний (1e-4)
    res3c = run_experiment(
        name="Завдання 3c: Зламаний (NOISE=1e-4)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-4,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp3c_broken.png")
    )

    # ============================================================
    # ЗАВДАННЯ 4: Дослідження INITIAL_GUESS
    # ============================================================
    # 4a: Добре [50000, 50000]
    res4a = run_experiment(
        name="Завдання 4a: Добре (GUESS=[50000, 50000])",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp4a_good_guess.png")
    )

    # 4b: Погане [0, 0]
    res4b = run_experiment(
        name="Завдання 4b: Погане (GUESS=[0, 0])",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[0, 0],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp4b_bad_guess.png")
    )

    # 4c: Дуже погане [-500000, -500000]
    res4c = run_experiment(
        name="Завдання 4c: Дуже погане (GUESS=[-500000, -500000])",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[-500000, -500000],
        max_iterations=100000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp4c_worst_guess.png")
    )

    # ============================================================
    # ЗАВДАННЯ 5: Дослідження Геометрії (GDOP)
    # ============================================================
    # 5a: Хороша геометрія
    res5a = run_experiment(
        name="Завдання 5a: Хороша геометрія (ціль всередині)",
        base_stations=BASE_STATIONS,
        true_position=[45000, 35000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp5a_good_geom.png")
    )

    # 5b: Погана геометрія
    res5b = run_experiment(
        name="Завдання 5b: Погана геометрія (ціль далеко збоку)",
        base_stations=BASE_STATIONS,
        true_position=[45000, -135000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp5b_bad_geom.png")
    )

    # ============================================================
    # ЗАВДАННЯ 6: Дослідження TOLERANCE
    # ============================================================
    # 6a: Швидко і брудно (TOLERANCE = 1e-2)
    res6a = run_experiment(
        name="Завдання 6a: Швидко і брудно (TOL=1e-2)",
        base_stations=BASE_STATIONS,
        true_position=[45000, -135000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-2,
        save_path=os.path.join(img_dir, "exp6a_fast.png")
    )

    # 6b: Базовий (TOLERANCE = 1e-7)
    res6b = run_experiment(
        name="Завдання 6b: Базовий (TOL=1e-7)",
        base_stations=BASE_STATIONS,
        true_position=[45000, -135000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=10000,
        tolerance=1e-7,
        save_path=os.path.join(img_dir, "exp6b_baseline.png")
    )

    # 6c: Надточний (TOLERANCE = 1e-12)
    res6c = run_experiment(
        name="Завдання 6c: Надточний (TOL=1e-12)",
        base_stations=BASE_STATIONS,
        true_position=[45000, -135000],
        noise_level=1e-6,
        learning_rate=0.01,
        initial_guess=[50000, 50000],
        max_iterations=100000,
        tolerance=1e-12,
        save_path=os.path.join(img_dir, "exp6c_precise.png")
    )

    # ============================================================
    # Зведені таблиці
    # ============================================================
    print("\n" + "="*70)
    print("  ЗВЕДЕНА ТАБЛИЦЯ: Завдання 3 (Вплив шуму)")
    print("="*70)
    print(f"  {'NOISE_LEVEL (с)':<20} {'Шум (м)':<15} {'Похибка (м)':<15}")
    print(f"  {'-'*50}")
    for label, r in [("1e-9", res3a), ("1e-6", res3b), ("1e-4", res3c)]:
        print(f"  {label:<20} {r['noise_meters']:<15.2f} {r['error']:<15.2f}")

    print("\n" + "="*70)
    print("  ЗВЕДЕНА ТАБЛИЦЯ: Завдання 4 (Початкова точка)")
    print("="*70)
    print(f"  {'INITIAL_GUESS':<25} {'Ітерацій':<15} {'Похибка (м)':<15}")
    print(f"  {'-'*55}")
    for label, r in [("[50000,50000]", res4a), ("[0,0]", res4b), ("[-500000,-500000]", res4c)]:
        print(f"  {label:<25} {r['iterations']:<15} {r['error']:<15.2f}")

    print("\n" + "="*70)
    print("  ЗВЕДЕНА ТАБЛИЦЯ: Завдання 6 (TOLERANCE)")
    print("="*70)
    print(f"  {'TOLERANCE':<15} {'Ітерацій':<15} {'Похибка (м)':<15} {'Фін. Loss':<15}")
    print(f"  {'-'*60}")
    for label, r in [("1e-2", res6a), ("1e-7", res6b), ("1e-12", res6c)]:
        print(f"  {label:<15} {r['iterations']:<15} {r['error']:<15.2f} {r['final_loss']:<15.6e}")

    print("\n✅ Усі експерименти завершено. Графіки збережено у папці img/")
