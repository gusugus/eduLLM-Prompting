import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from sklearn.metrics import r2_score, mean_absolute_error
from scipy import stats
from mpl_toolkits.mplot3d import Axes3D

# Cargar datos
df = pd.read_csv('logss/llm_timing.csv')
df_success = df[df['success'] == True].copy()

# Eliminar outlier extremo
df_clean = df_success[df_success['response_time_ms'] < 100000].copy()

# =============================================
# ANÁLISIS CON DOS VARIABLES: poolside
# =============================================
modelo = 'poolside/laguna-m.1:free'
df_modelo = df_clean[df_clean['model'] == modelo].copy()

print("="*70)
print(f"ANÁLISIS MULTIVARIABLE: {modelo}")
print("="*70)

# Preparar datos con DOS variables
X = df_modelo[['prompt_length_chars', 'num_questions']].values
y = df_modelo['response_time_ms'].values

# =============================================
# 1. REGRESIÓN LINEAL MÚLTIPLE
# =============================================
lr_multiple = LinearRegression()
lr_multiple.fit(X, y)
y_pred_multiple = lr_multiple.predict(X)

r2_multiple = r2_score(y, y_pred_multiple)
mae_multiple = mean_absolute_error(y, y_pred_multiple)

print("\n REGRESIÓN LINEAL MÚLTIPLE:")
print(f"  Ecuación: Tiempo = {lr_multiple.intercept_:.2f} + {lr_multiple.coef_[0]:.4f}*caracteres + {lr_multiple.coef_[1]:.2f}*preguntas")
print(f"  R² = {r2_multiple:.4f} (explica el {r2_multiple*100:.1f}% de la variabilidad)")
print(f"  MAE = {mae_multiple:.0f}ms (±{mae_multiple/1000:.1f} segundos)")

# Comparar con el modelo de una sola variable
X_simple = df_modelo[['prompt_length_chars']].values
lr_simple = LinearRegression()
lr_simple.fit(X_simple, y)
y_pred_simple = lr_simple.predict(X_simple)
r2_simple = r2_score(y, y_pred_simple)

print(f"\n Comparación:")
print(f"  Solo caracteres: R² = {r2_simple:.4f}")
print(f"  Caracteres + preguntas: R² = {r2_multiple:.4f}")
print(f"  Mejora: {((r2_multiple - r2_simple)/r2_simple)*100:.1f}%")

# =============================================
# 2. ANÁLISIS DE CORRELACIÓN
# =============================================
print("\n" + "="*70)
print("MATRIZ DE CORRELACIÓN")
print("="*70)
correlation_matrix = df_modelo[['prompt_length_chars', 'num_questions', 'response_time_ms']].corr()
print(correlation_matrix.round(4))
