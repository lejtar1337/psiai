import csv
import math
import random
from collections import Counter

# 
# 1. WCZYTANIE LOKALNEGO PLIKU iris.data
# 
def load_iris_from_file(filepath="iris.data"):
    X, y = [], []
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or len(row) < 5:
                continue  # Pomija puste linie na końcu pliku iris.data
            features = [float(val) for val in row[:4]]
            label = row[4].strip()
            X.append(features)
            y.append(label)
    return X, y

# 
# 2. LOSOWY PODZIAŁ DANYCH (60% / 40%)
# 
def train_test_split_custom(X, y, train_ratio=0.6, seed=42):
    random.seed(seed)
    indices = list(range(len(X)))
    random.shuffle(indices)

    split_idx = int(len(X) * train_ratio)
    train_idx = indices[:split_idx]
    test_idx = indices[split_idx:]

    X_train = [X[i] for i in train_idx]
    X_test = [X[i] for i in test_idx]
    y_train = [y[i] for i in train_idx]
    y_test = [y[i] for i in test_idx]

    return X_train, X_test, y_train, y_test

#
# 3. NORMALIZACJA MIN-MAX DO ZAKRESU [0, 1]
# 
def normalize_min_max(X_train, X_test):
    n_features = len(X_train[0])
    min_vals = [min(row[j] for row in X_train) for j in range(n_features)]
    max_vals = [max(row[j] for row in X_train) for j in range(n_features)]

    def scale(dataset):
        scaled = []
        for row in dataset:
            new_row = []
            for j in range(n_features):
                denom = max_vals[j] - min_vals[j]
                val = (row[j] - min_vals[j]) / denom if denom != 0 else 0.0
                new_row.append(val)
            scaled.append(new_row)
        return scaled

    return scale(X_train), scale(X_test)

# 
# 4. METRYKI I ALGORYTM kNN
#
def euclidean_distance(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

def manhattan_distance(a, b):
    return sum(abs(x - y) for x, y in zip(a, b))

class CustomKNN:
    def __init__(self, k=3, metric="euclidean"):
        self.k = k
        self.metric = metric

    def fit(self, X_train, y_train):
        self.X_train = X_train
        self.y_train = y_train

    def _distance(self, a, b):
        if self.metric == "euclidean":
            return euclidean_distance(a, b)
        elif self.metric == "manhattan":
            return manhattan_distance(a, b)
        raise ValueError("Nieznana metryka")

    def predict_one(self, x):
        distances = [
            (self._distance(x, x_tr), label)
            for x_tr, label in zip(self.X_train, self.y_train)
        ]
        distances.sort(key=lambda pair: pair[0])
        k_labels = [label for _, label in distances[:self.k]]
        return Counter(k_labels).most_common(1)[0][0]

    def accuracy(self, X, y_true):
        correct = sum(1 for x, y in zip(X, y_true) if self.predict_one(x) == y)
        return (correct / len(y_true)) * 100.0

# 
# 5. URUCHOMIENIE EKSPERYMENTÓW DLA IRIS
# 
def main():
    X, y = load_iris_from_file("iris.data")
    X_train, X_test, y_train, y_test = train_test_split_custom(X, y, train_ratio=0.6, seed=42)
    X_train_norm, X_test_norm = normalize_min_max(X_train, X_test)

    k_values = [1, 3, 5, 7, 9]
    metrics = ["euclidean", "manhattan"]

    print(f"\n{'='*62}")
    print(f"ZBIÓR: IRIS (Uczący: {len(y_train)} próbek, Testowy: {len(y_test)} próbek)")
    print(f"{'='*62}")
    print(f"{'Metryka':<15} | {'k':<5} | {'Uczący [%]':<15} | {'Testowy [%]':<15}")
    print("-" * 62)

    for metric in metrics:
        for k in k_values:
            knn = CustomKNN(k=k, metric=metric)
            knn.fit(X_train_norm, y_train)
            acc_train = knn.accuracy(X_train_norm, y_train)
            acc_test = knn.accuracy(X_test_norm, y_test)
            print(f"{metric.capitalize():<15} | {k:<5} | {acc_train:<15.2f} | {acc_test:<15.2f}")

if __name__ == "__main__":
    main()