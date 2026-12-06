"""Lab 1, step 1: where is the 80% model wrong?"""
from sklearn.metrics import confusion_matrix
from common import note69_model

model, X_test, y_test = note69_model()
guess = model.predict(X_test)
print(f"Accuracy: {model.score(X_test, y_test):.1%}\n")

(tn, fp), (fn, tp) = confusion_matrix(y_test, guess)
print("                 guessed on time   guessed late")
print(f"really on time   {tn:>15}   {fp:>12}")
print(f"really late      {fn:>15}   {tp:>12}\n")

late = tp + fn
print(f"Late loans in the test set: {late}")
print(f"  caught (reminder sent):   {tp}")
print(f"  missed (no reminder):     {fn}")
print(f"Reminders sent to on-time members: {fp}")
