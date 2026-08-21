# ============================================================
# BACKTEST COMPLETO - EURUSDm
# LIQUIDITY + BARRIDO + CONFIRMACION
# ============================================================

import pandas as pd
import numpy as np

from estrategia import buscar_senal


# ============================================================
# CONFIGURACION
# ============================================================

SYMBOL = "EURUSDm"

# Riesgo teorico por operacion
RIESGO_USD = 10.0

# Riesgo / beneficio
RR = 2.0

# Maximo de velas M5 que se revisan despues de la entrada
MAX_VELAS = 100


# ============================================================
# SIMULAR OPERACION
# ============================================================

def simular_operacion(
    m5,
    indice_entrada,
    tipo,
    entry,
    sl,
    tp
):

    fin = min(
        indice_entrada + MAX_VELAS,
        len(m5)
    )

    for i in range(
        indice_entrada,
        fin
    ):

        vela = m5.iloc[i]

        # ====================================================
        # COMPRA
        # ====================================================

        if tipo == "BUY":

            toco_sl = (
                vela["low"] <= sl
            )

            toco_tp = (
                vela["high"] >= tp
            )

            # Si toca SL y TP en la misma vela,
            # tomamos LOSS de forma conservadora.

            if toco_sl and toco_tp:

                return {
                    "resultado": "LOSS",
                    "salida": sl,
                    "velas": i - indice_entrada + 1
                }

            if toco_sl:

                return {
                    "resultado": "LOSS",
                    "salida": sl,
                    "velas": i - indice_entrada + 1
                }

            if toco_tp:

                return {
                    "resultado": "WIN",
                    "salida": tp,
                    "velas": i - indice_entrada + 1
                }

        # ====================================================
        # VENTA
        # ====================================================

        elif tipo == "SELL":

            toco_sl = (
                vela["high"] >= sl
            )

            toco_tp = (
                vela["low"] <= tp
            )

            if toco_sl and toco_tp:

                return {
                    "resultado": "LOSS",
                    "salida": sl,
                    "velas": i - indice_entrada + 1
                }

            if toco_sl:

                return {
                    "resultado": "LOSS",
                    "salida": sl,
                    "velas": i - indice_entrada + 1
                }

            if toco_tp:

                return {
                    "resultado": "WIN",
                    "salida": tp,
                    "velas": i - indice_entrada + 1
                }

    # ========================================================
    # NO TOCO NI SL NI TP
    # ========================================================

    return {
        "resultado": "OPEN",
        "salida": m5.iloc[fin - 1]["close"],
        "velas": fin - indice_entrada
    }


# ============================================================
# EJECUTAR BACKTEST
# ============================================================

def ejecutar_backtest(datos):

    print("\n")
    print("=" * 60)
    print("              EJECUTANDO BACKTEST")
    print("=" * 60)

    # ========================================================
    # OBTENER DATOS
    # ========================================================

    h1 = datos["H1"]

    m15 = datos["M15"]

    m5 = datos["M5"]

    print("\nDatos recibidos correctamente:")

    print(
        "H1 :",
        len(h1),
        "velas"
    )

    print(
        "M15:",
        len(m15),
        "velas"
    )

    print(
        "M5 :",
        len(m5),
        "velas"
    )

    # ========================================================
    # BUSCAR SEÑALES
    # ========================================================

    print("\nBuscando señales de liquidez...")

    try:

        senales = buscar_senal(
            m5,
            h1
        )

    except Exception as e:

        print("\nERROR EN LA ESTRATEGIA:")
        print(e)

        return pd.DataFrame()

    # ========================================================
    # VERIFICAR SEÑALES
    # ========================================================

    if senales is None:

        print(
            "\nLa estrategia no devolvio datos."
        )

        return pd.DataFrame()

    if senales.empty:

        print(
            "\nNo se encontraron señales."
        )

        return pd.DataFrame()

    print(
        "\nSe encontraron",
        len(senales),
        "señales."
    )

    # ========================================================
    # RESULTADOS
    # ========================================================

    operaciones = []

    # ========================================================
    # RECORRER TODAS LAS SEÑALES
    # ========================================================

    for numero, (_, senal) in enumerate(
        senales.iterrows(),
        start=1
    ):

        tiempo_entrada = senal["time"]

        # ----------------------------------------------------
        # Buscar vela correspondiente
        # ----------------------------------------------------

        indices = m5.index[
            m5["time"] >= tiempo_entrada
        ]

        if len(indices) == 0:

            continue

        indice = indices[0]

        # ----------------------------------------------------
        # Datos de entrada
        # ----------------------------------------------------

        tipo = str(
            senal["tipo"]
        )

        modelo = str(
            senal["modelo"]
        )

        tendencia = str(
            senal["tendencia"]
        )

        entry = float(
            senal["entry"]
        )

        sl = float(
            senal["sl"]
        )

        tp = float(
            senal["tp"]
        )

        # ----------------------------------------------------
        # Validar operación
        # ----------------------------------------------------

        if tipo == "BUY":

            riesgo = entry - sl

        else:

            riesgo = sl - entry

        if riesgo <= 0:

            continue

        # ----------------------------------------------------
        # Simular operación
        # ----------------------------------------------------

        resultado = simular_operacion(

            m5,

            indice + 1,

            tipo,

            entry,

            sl,

            tp

        )

        # ====================================================
        # RESULTADO MONETARIO
        # ====================================================

        if resultado["resultado"] == "WIN":

            beneficio = (
                RIESGO_USD * RR
            )

        elif resultado["resultado"] == "LOSS":

            beneficio = (
                -RIESGO_USD
            )

        else:

            beneficio = 0.0

        # ====================================================
        # GUARDAR OPERACION
        # ====================================================

        operaciones.append({

            "numero":
                numero,

            "fecha":
                tiempo_entrada,

            "tipo":
                tipo,

            "modelo":
                modelo,

            "tendencia":
                tendencia,

            "entry":
                entry,

            "sl":
                sl,

            "tp":
                tp,

            "riesgo_precio":
                riesgo,

            "resultado":
                resultado["resultado"],

            "salida":
                resultado["salida"],

            "velas":
                resultado["velas"],

            "beneficio_usd":
                beneficio

        })

    # ========================================================
    # CREAR DATAFRAME
    # ========================================================

    if len(operaciones) == 0:

        print(
            "\nNo se pudieron simular operaciones."
        )

        return pd.DataFrame()

    resultados = pd.DataFrame(
        operaciones
    )

    # ========================================================
    # CALCULAR BALANCE ACUMULADO
    # ========================================================

    resultados["balance_acumulado"] = (
        resultados["beneficio_usd"]
        .cumsum()
    )

    # ========================================================
    # DRAWDOWN
    # ========================================================

    resultados["max_balance"] = (
        resultados["balance_acumulado"]
        .cummax()
    )

    resultados["drawdown"] = (
        resultados["balance_acumulado"]
        -
        resultados["max_balance"]
    )

    # ========================================================
    # GUARDAR CSV
    # ========================================================

    archivo = (
        "resultados_EURUSDm.csv"
    )

    resultados.to_csv(
        archivo,
        index=False
    )

    print(
        "\nResultados guardados en:"
    )

    print(
        archivo
    )

    return resultados


# ============================================================
# MOSTRAR RESULTADOS
# ============================================================

def mostrar_resultados(resultados):

    print("\n")

    print("=" * 60)
    print("             RESULTADOS EURUSDm")
    print("=" * 60)

    # ========================================================
    # VERIFICAR
    # ========================================================

    if resultados is None:

        print(
            "\nNo existen resultados."
        )

        return

    if resultados.empty:

        print(
            "\nNo existen operaciones."
        )

        return

    # ========================================================
    # OPERACIONES
    # ========================================================

    total = len(
        resultados
    )

    wins = (
        resultados["resultado"]
        == "WIN"
    ).sum()

    losses = (
        resultados["resultado"]
        == "LOSS"
    ).sum()

    abiertas = (
        resultados["resultado"]
        == "OPEN"
    ).sum()

    cerradas = (
        wins + losses
    )

    # ========================================================
    # WIN RATE
    # ========================================================

    if cerradas > 0:

        winrate = (
            wins
            /
            cerradas
            *
            100
        )

    else:

        winrate = 0.0

    # ========================================================
    # GANANCIAS
    # ========================================================

    ganancias = resultados[
        resultados["beneficio_usd"] > 0
    ]["beneficio_usd"].sum()

    # ========================================================
    # PERDIDAS
    # ========================================================

    perdidas = abs(
        resultados[
            resultados["beneficio_usd"] < 0
        ]["beneficio_usd"].sum()
    )

    # ========================================================
    # RESULTADO NETO
    # ========================================================

    resultado_neto = (
        resultados[
            "beneficio_usd"
        ].sum()
    )

    # ========================================================
    # PROFIT FACTOR
    # ========================================================

    if perdidas > 0:

        profit_factor = (
            ganancias
            /
            perdidas
        )

    else:

        profit_factor = np.inf

    # ========================================================
    # EXPECTATIVA
    # ========================================================

    if cerradas > 0:

        expectativa = (
            resultado_neto
            /
            cerradas
        )

    else:

        expectativa = 0.0

    # ========================================================
    # MAX DRAWDOWN
    # ========================================================

    max_drawdown = (
        resultados["drawdown"].min()
    )

    # ========================================================
    # MOSTRAR RESULTADOS
    # ========================================================

    print(
        f"\nSímbolo              : {SYMBOL}"
    )

    print(
        f"Operaciones totales  : {total}"
    )

    print(
        f"Operaciones cerradas : {cerradas}"
    )

    print(
        f"Ganadoras            : {wins}"
    )

    print(
        f"Perdedoras           : {losses}"
    )

    print(
        f"Sin cerrar           : {abiertas}"
    )

    print(
        f"Win Rate             : {winrate:.2f}%"
    )

    if np.isinf(
        profit_factor
    ):

        print(
            "Profit Factor        : INFINITO"
        )

    else:

        print(
            f"Profit Factor        : {profit_factor:.2f}"
        )

    print(
        f"Ganancia total       : ${ganancias:.2f}"
    )

    print(
        f"Pérdida total        : ${perdidas:.2f}"
    )

    print(
        f"Resultado neto       : ${resultado_neto:.2f}"
    )

    print(
        f"Expectativa/Trade    : ${expectativa:.2f}"
    )

    print(
        f"Max Drawdown         : ${max_drawdown:.2f}"
    )

    print("=" * 60)

    # ========================================================
    # PUNTO DE EQUILIBRIO
    # ========================================================

    print("\nANÁLISIS:")

    print(
        "RR utilizado         : 1:2"
    )

    print(
        "Win Rate equilibrio  : 33.33%"
    )

    # ========================================================
    # EVALUACION
    # ========================================================

    if profit_factor > 1:

        print(
            "\n🟢 RESULTADO POSITIVO"
        )

        print(
            "La estrategia fue rentable "
            "en este periodo del backtest."
        )

    elif profit_factor == 1:

        print(
            "\n🟡 RESULTADO NEUTRO"
        )

        print(
            "La estrategia terminó "
            "aproximadamente en equilibrio."
        )

    else:

        print(
            "\n🔴 RESULTADO NEGATIVO"
        )

        print(
            "La estrategia perdió dinero "
            "en este periodo del backtest."
        )

    # ========================================================
    # BUY / SELL
    # ========================================================

    print("\n")
    print("=" * 60)
    print("                 BUY / SELL")
    print("=" * 60)

    for tipo in [
        "BUY",
        "SELL"
    ]:

        grupo = resultados[
            resultados["tipo"] == tipo
        ]

        if grupo.empty:

            print(
                f"{tipo}: 0 operaciones"
            )

            continue

        w = (
            grupo["resultado"]
            == "WIN"
        ).sum()

        l = (
            grupo["resultado"]
            == "LOSS"
        ).sum()

        c = w + l

        if c > 0:

            wr = (
                w
                /
                c
                *
                100
            )

        else:

            wr = 0

        print(
            f"{tipo}: "
            f"{len(grupo)} operaciones | "
            f"W = {w} | "
            f"L = {l} | "
            f"Win Rate = {wr:.2f}%"
        )

    # ========================================================
    # MODELOS
    # ========================================================

    print("\n")
    print("=" * 60)
    print("                 MODELOS")
    print("=" * 60)

    if "modelo" in resultados.columns:

        modelos = (
            resultados["modelo"]
            .dropna()
            .unique()
        )

        for modelo in modelos:

            grupo = resultados[
                resultados["modelo"]
                == modelo
            ]

            w = (
                grupo["resultado"]
                == "WIN"
            ).sum()

            l = (
                grupo["resultado"]
                == "LOSS"
            ).sum()

            c = w + l

            if c > 0:

                wr = (
                    w
                    /
                    c
                    *
                    100
                )

            else:

                wr = 0

            print(
                f"{modelo}: "
                f"{len(grupo)} operaciones | "
                f"W = {w} | "
                f"L = {l} | "
                f"Win Rate = {wr:.2f}%"
            )

    # ========================================================
    # ARCHIVO FINAL
    # ========================================================

    archivo = (
        "resultados_EURUSDm.csv"
    )

    resultados.to_csv(
        archivo,
        index=False
    )

    print("\n")
    print(
        "📁 Archivo CSV generado:"
    )

    print(
        archivo
    )

    print("=" * 60)