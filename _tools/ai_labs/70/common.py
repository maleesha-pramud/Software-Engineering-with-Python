"""Shared helpers for note 70: load data and train the depth-3 model from note 69."""
import csv
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

FEATURES = ["pages", "past_late", "days_allowed", "exam_season"]

def load(name, features=FEATURES):
    rows = list(csv.DictReader(open(name)))
    return [[float(r[f]) for f in features] for r in rows], [int(r["late"]) for r in rows]

def split(X, y):
    return train_test_split(X, y, test_size=0.2, random_state=0)

def note69_model():
    X, y = load("loans.csv")
    X_train, X_test, y_train, y_test = split(X, y)
    model = DecisionTreeClassifier(max_depth=3, random_state=0).fit(X_train, y_train)
    return model, X_test, y_test
