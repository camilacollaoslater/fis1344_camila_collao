import tensorflow as tf
import jax.numpy as jnp
from jax import grad, jit, random
import matplotlib.pyplot as plt

#Cargamos los datos y los dejamos listos para la red.
(train_images, train_labels), (test_images, test_labels) = (
    tf.keras.datasets.fashion_mnist.load_data()
)
train_images = jnp.array(train_images.reshape(-1, 784)) / 255.0
test_images = jnp.array(test_images.reshape(-1, 784)) / 255.0
train_labels = jnp.array(train_labels)
test_labels = jnp.array(test_labels)
y_test = jnp.eye(10)[test_labels]

def inicializar_pesos():
    rng = random.PRNGKey(0)
    return [
        random.normal(rng, (784, 300)) * 0.01, jnp.zeros(300),
        random.normal(rng, (300, 100)) * 0.01, jnp.zeros(100),
        random.normal(rng, (100, 10)) * 0.01, jnp.zeros(10)
    ]

def mlp(params, x):
    w1, b1, w2, b2, w3, b3 = params
    a1 = jnp.maximum(0, jnp.dot(x, w1) + b1)
    a2 = jnp.maximum(0, jnp.dot(a1, w2) + b2)
    z = jnp.dot(a2, w3) + b3
    exp_z = jnp.exp(z - jnp.max(z, axis=-1, keepdims=True))
    return exp_z / jnp.sum(exp_z, axis=-1, keepdims=True)

@jit
def perdida(params, x, y):
    preds = mlp(params, x)
    return -jnp.mean(
        jnp.sum(y * jnp.log(jnp.maximum(preds, 1e-8)), axis=-1)
    )

@jit
def precision(params, x, y):
    return jnp.mean(jnp.argmax(mlp(params, x), axis=1) == y)

learning_rate = 0.01

@jit
def gradiente(params, estado, x, y):
    grads = grad(perdida)(params, x, y)
    params = [p - learning_rate * g for p, g in zip(params, grads)]
    return params, estado

@jit
def momentum(params, estado, x, y):
    grads = grad(perdida)(params, x, y)
    # Guardamos parte del impulso de los pasos anteriores.
    estado = [0.9 * v + g for v, g in zip(estado, grads)]
    params = [p - learning_rate * v for p, v in zip(params, estado)]
    return params, estado

@jit
def rmsprop(params, estado, x, y):
    grads = grad(perdida)(params, x, y)
    # Ajustamos cada paso con los gradientes al cuadrado.
    estado = [0.9 * s + 0.1 * g**2 for s, g in zip(estado, grads)]
    params = [
        p - learning_rate * g / (jnp.sqrt(s) + 1e-8)
        for p, g, s in zip(params, grads, estado)
    ]
    return params, estado

epochs, batch_size = 30, 64
resultados = {}

for nombre, actualizar in {
    "Gradiente": gradiente,
    "Momentum": momentum,
    "RMSProp": rmsprop
}.items():
    #usamos el mismo punto de partida en los tres casos.
    params = inicializar_pesos()
    estado = [jnp.zeros_like(p) for p in params]
    precisiones = []

    for _ in range(epochs):
        for i in range(len(train_images) // batch_size):
            inicio, fin = i * batch_size, (i + 1) * batch_size
            x = train_images[inicio:fin]
            y = jnp.eye(10)[train_labels[inicio:fin]]
            params, estado = actualizar(params, estado, x, y)

        precisiones.append(
            float(precision(params, test_images, test_labels))
        )

    error = float(perdida(params, test_images, y_test))
    resultados[nombre] = (precisiones[-1], error)
    print(
        f"{nombre}: precisión = {precisiones[-1]:.2%}, "
        f"pérdida = {error:.4f}"
    )
    plt.plot(range(1, epochs + 1), precisiones, label=nombre)

#Comparamos lo que salió en cada método.
print("\nComparación con el gradiente básico:")
for nombre in ["Momentum", "RMSProp"]:
    diferencia = 100 * (
        resultados[nombre][0] - resultados["Gradiente"][0]
    )
    print(
        f"{nombre}: {diferencia:+.2f} puntos porcentuales "
        "de precisión."
    )

print("Una diferencia positiva significa más aciertos; una negativa, menos.")

mejor = max(resultados, key=lambda n: resultados[n][0])
menor = min(resultados, key=lambda n: resultados[n][1])

print(
    f"{mejor} obtuvo la mayor precisión "
    f"y {menor} la menor pérdida final."
)
print(
    "Momentum acumula el impulso de pasos anteriores y puede acelerar "
    "el avance. RMSProp ajusta el tamaño de cada paso con el promedio "
    "de los gradientes al cuadrado. Por eso sus curvas pueden avanzar "
    "de forma distinta."
)
print(
    "Estos resultados corresponden a una tasa de aprendizaje de 0.01 "
    "en los tres métodos; no significan que uno sea siempre el mejor."
)

plt.xlabel("Época")
plt.ylabel("Precisión en test")
plt.legend()
plt.show()

# Calificación tarea 11: 7.0
# Rúbrica: base 1 + funcionamiento 4/4 + comentarios 1/1 + claridad 1/1 = 7.0
# Descuento por atraso: 0 punto(s)
