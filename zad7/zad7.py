import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import sympy as sp


def parse_function(expr_str: str):
    """
    Parsuje tekstowy wzór funkcji f(x) za pomocą SymPy i kompiluje go
    do szybkiej funkcji numerycznej (NumPy).
    """
    x = sp.Symbol('x')
    # Zamiana znaku potęgowania '^' na '**' dla wygody użytkownika
    expr_str = expr_str.replace('^', '**')
    expr = sp.sympify(expr_str)
    func = sp.lambdify(x, expr, modules=['numpy'])
    return func, expr


def hill_climbing(func, domain, mode='min', max_iter=300, step_size=0.05):
    """
    Algorytm Hill Climbing (lokalne przeszukiwanie sąsiedztwa).
    """
    a, b = domain
    # Losowy punkt startowy
    current_x = np.random.uniform(a, b)
    current_y = float(func(current_x))

    best_x, best_y = current_x, current_y
    history = [(current_x, current_y, best_x, best_y, 0.0)]

    for i in range(1, max_iter + 1):
        # Generujemy dwóch bliskich sąsiadów (w lewo i w prawo)
        candidates = [
            np.clip(current_x - step_size, a, b),
            np.clip(current_x + step_size, a, b)
        ]
        
        improved = False
        for cand_x in candidates:
            cand_y = float(func(cand_x))
            is_better = (cand_y < current_y) if mode == 'min' else (cand_y > current_y)
            
            if is_better:
                current_x, current_y = cand_x, cand_y
                best_x, best_y = current_x, current_y
                improved = True

        history.append((current_x, current_y, best_x, best_y, 0.0))

        # Jeśli żaden sąsiad nie poprawia wyniku, osiągnęliśmy ekstremum lokalne
        if not improved:
            break

    return history


def simulated_annealing(func, domain, mode='min', cooling='geometric',
                        max_iter=400, t_start=10.0, t_end=0.001):
    """
    Algorytm Symulowanego Wyżarzania (globalne przeszukiwanie z kontrolą temperatury).
    """
    a, b = domain
    span = b - a

    current_x = np.random.uniform(a, b)
    current_y = float(func(current_x))
    best_x, best_y = current_x, current_y

    T = t_start
    # Współczynniki schładzania dobrane tak, aby w max_iter osiągnąć t_end
    alpha = (t_end / t_start) ** (1.0 / max_iter)
    beta = (t_start - t_end) / max_iter

    history = [(current_x, current_y, best_x, best_y, T)]

    for i in range(1, max_iter + 1):
        # Zasięg skoku zależy od aktualnej temperatury (im wyższa T, tym dalsze skoki)
        step_scale = max(0.01, (T / t_start)) * (span * 0.35)
        cand_x = np.clip(current_x + np.random.normal(0, step_scale), a, b)
        cand_y = float(func(cand_x))

        # Różnica wartości (delta < 0 oznacza poprawę)
        delta = (cand_y - current_y) if mode == 'min' else (current_y - cand_y)

        # Akceptacja lepszego stanu lub gorszego z prawdopodobieństwem exp(-delta / T)
        if delta < 0 or (T > 0 and np.random.rand() < np.exp(-delta / T)):
            current_x, current_y = cand_x, cand_y

            # Aktualizacja najlepszego znanego globalnie wyniku
            if (mode == 'min' and current_y < best_y) or (mode == 'max' and current_y > best_y):
                best_x, best_y = current_x, current_y

        history.append((current_x, current_y, best_x, best_y, T))

        # Aktualizacja temperatury według wybranej strategii
        if cooling == 'geometric':
            T *= alpha
        elif cooling == 'linear':
            T = max(0.0, T - beta)

    return history


def get_user_input():
    print("=== WYSZUKIWANIE EKSTREMUM FUNKCJI ===")
    expr_str = input("Podaj wzór funkcji f(x) [domyślnie: x^2 - 10*cos(2*pi*x) + x/5]: ").strip()
    if not expr_str:
        expr_str = "x^2 - 10*cos(2*pi*x) + x/5"

    domain_str = input("Podaj przedział [a, b] oddzielony przecinkiem [domyślnie: -5, 5]: ").strip()
    if not domain_str:
        a, b = -5.0, 5.0
    else:
        a, b = map(float, domain_str.replace('[', '').replace(']', '').split(','))

    mode = input("Rodzaj ekstremum (min / max) [domyślnie: min]: ").strip().lower()
    if mode not in ('min', 'max'):
        mode = 'min'

    algo = input("Algorytm (1 - Hill Climbing, 2 - Simulated Annealing) [domyślnie: 2]: ").strip()
    cooling = 'geometric'
    if algo == '1':
        algo_name = 'hc'
    else:
        algo_name = 'sa'
        c_choice = input("Strategia ochładzania (1 - Geometryczna, 2 - Liniowa) [domyślnie: 1]: ").strip()
        cooling = 'linear' if c_choice == '2' else 'geometric'

    return expr_str, (a, b), mode, algo_name, cooling


def animate_search(func, parsed_expr, domain, mode, algo_name, cooling, history):
    a, b = domain
    x_vals = np.linspace(a, b, 1000)
    y_vals = func(x_vals)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(x_vals, y_vals, color='#1f77b4', linewidth=2, label=f"$f(x) = {sp.latex(parsed_expr)}$")
    
    # Elementy dynamiczne animacji
    current_point, = ax.plot([], [], 'ro', markersize=9, label='Aktualny stan (x, y)')
    best_point, = ax.plot([], [], 'g*', markersize=14, label='Najlepsze znalezione ekstremum')
    trail_line, = ax.plot([], [], 'r--', alpha=0.35, linewidth=1)
    
    info_text = ax.text(
        0.02, 0.96, '', transform=ax.transAxes, verticalalignment='top',
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.85)
    )

    algo_title = "Hill Climbing" if algo_name == 'hc' else f"Simulated Annealing ({cooling})"
    ax.set_title(f"{algo_title} — szukanie: {mode.upper()} na przedziale [{a}, {b}]")
    ax.set_xlabel("x")
    ax.set_ylabel("f(x)")
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.legend(loc='lower right')

    trail_x, trail_y = [], []

    def init():
        current_point.set_data([], [])
        best_point.set_data([], [])
        trail_line.set_data([], [])
        info_text.set_text('')
        return current_point, best_point, trail_line, info_text

    def update(frame):
        curr_x, curr_y, best_x, best_y, temp = history[frame]
        
        # Zostawiamy ślad ostatnich 25 kroków dla czytelności
        trail_x.append(curr_x)
        trail_y.append(curr_y)
        if len(trail_x) > 25:
            trail_x.pop(0)
            trail_y.pop(0)

        current_point.set_data([curr_x], [curr_y])
        best_point.set_data([best_x], [best_y])
        trail_line.set_data(trail_x, trail_y)

        temp_info = f"\nTemperatura T: {temp:.4f}" if algo_name == 'sa' else ""
        info_text.set_text(
            f"Krok: {frame} / {len(history) - 1}{temp_info}\n"
            f"Aktualny: x = {curr_x:.4f}, y = {curr_y:.4f}\n"
            f"Najlepszy ({mode}): x = {best_x:.5f}, y = {best_y:.5f}"
        )
        return current_point, best_point, trail_line, info_text

    anim = FuncAnimation(
        fig, update, frames=len(history), init_func=init,
        interval=40, blit=True, repeat=False
    )
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    expr_str, domain, mode, algo_name, cooling = get_user_input()

    try:
        func, parsed_expr = parse_function(expr_str)
        # Testowe wywołanie w celu weryfikacji poprawności wzoru
        _ = func(np.linspace(domain[0], domain[1], 5))
    except Exception as e:
        print(f"Błąd parsowania wzoru funkcji: {e}")
        exit(1)

    if algo_name == 'hc':
        # Krok dobrany proporcjonalnie do szerokości przedziału
        step = (domain[1] - domain[0]) / 200.0
        history = hill_climbing(func, domain, mode=mode, max_iter=300, step_size=step)
    else:
        history = simulated_annealing(func, domain, mode=mode, cooling=cooling, max_iter=400)

    final_x, final_y = history[-1][2], history[-1][3]
    print("\n=== WYNIK KOŃCOWY ===")
    print(f"Rodzaj ekstremum: {mode.upper()}")
    print(f"Argument x = {final_x:.6f}")
    print(f"Wartość  y = {final_y:.6f}")

    animate_search(func, parsed_expr, domain, mode, algo_name, cooling, history)
    