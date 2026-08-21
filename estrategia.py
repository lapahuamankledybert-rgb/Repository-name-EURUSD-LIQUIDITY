# ============================================================
# ESTRATEGIA DE LIQUIDEZ
# EURUSDm
#
# Basada en el PDF:
# Liquidity Side Theory
#
# H1  -> Tendencia
# M15 -> Rango de Asia / Liquidez
# M5  -> Confirmación
# ============================================================

import pandas as pd
import numpy as np


# ============================================================
# CONFIGURACIÓN
# ============================================================

# Horario del rango de Asia
ASIA_INICIO = 0
ASIA_FIN = 7

# Horario donde buscamos la manipulación
SESION_INICIO = 7
SESION_FIN = 17

# Relación riesgo beneficio
RR = 2.0

# EMA para determinar tendencia H1
EMA_TENDENCIA = 50


# ============================================================
# 1. PREPARAR H1
# ============================================================

def preparar_h1(h1):

    df = h1.copy()

    df["ema50"] = (
        df["close"]
        .ewm(
            span=EMA_TENDENCIA,
            adjust=False
        )
        .mean()
    )

    # --------------------------------------------------------
    # Tendencia
    #
    # 1  = alcista
    # -1 = bajista
    # 0  = neutral
    # --------------------------------------------------------

    df["tendencia"] = 0

    df.loc[
        df["close"] > df["ema50"],
        "tendencia"
    ] = 1

    df.loc[
        df["close"] < df["ema50"],
        "tendencia"
    ] = -1

    return df


# ============================================================
# 2. CALCULAR RANGO DE ASIA
# ============================================================

def calcular_asia(m15):

    df = m15.copy()

    df["fecha"] = df["time"].dt.date

    df["hora"] = df["time"].dt.hour

    asia = df[
        (df["hora"] >= ASIA_INICIO)
        &
        (df["hora"] < ASIA_FIN)
    ]

    rango = (
        asia
        .groupby("fecha")
        .agg(
            asia_high=("high", "max"),
            asia_low=("low", "min")
        )
        .reset_index()
    )

    return rango


# ============================================================
# 3. AÑADIR TENDENCIA H1 A M15
# ============================================================

def agregar_tendencia(m15, h1):

    df = m15.copy()

    tendencia = preparar_h1(h1)

    tendencia = tendencia[
        [
            "time",
            "tendencia"
        ]
    ]

    df = pd.merge_asof(
        df.sort_values("time"),
        tendencia.sort_values("time"),
        on="time",
        direction="backward"
    )

    return df


# ============================================================
# 4. DETECTAR RANGO DE ASIA
# ============================================================

def preparar_m15(m15):

    df = m15.copy()

    df["fecha"] = df["time"].dt.date

    df["hora"] = df["time"].dt.hour

    rango = calcular_asia(df)

    df = df.merge(
        rango,
        on="fecha",
        how="left"
    )

    return df


# ============================================================
# 5. CONFIRMACIÓN MODELO 1 - COMPRA
# ============================================================

def modelo_1_compra(
    vela,
    asia_low
):

    # La vela toma liquidez debajo
    # del mínimo de Asia.

    tomo_liquidez = (
        vela["low"]
        < asia_low
    )

    # Luego cierra nuevamente
    # encima del nivel.

    cerro_encima = (
        vela["close"]
        > asia_low
    )

    return (
        tomo_liquidez
        and
        cerro_encima
    )


# ============================================================
# 6. CONFIRMACIÓN MODELO 1 - VENTA
# ============================================================

def modelo_1_venta(
    vela,
    asia_high
):

    # La vela toma liquidez
    # encima del máximo de Asia.

    tomo_liquidez = (
        vela["high"]
        > asia_high
    )

    # Luego cierra nuevamente
    # debajo del nivel.

    cerro_debajo = (
        vela["close"]
        < asia_high
    )

    return (
        tomo_liquidez
        and
        cerro_debajo
    )


# ============================================================
# 7. MODELO 2 - COMPRA
# ============================================================

def modelo_2_compra(
    vela_anterior,
    vela_actual,
    asia_low
):

    # Primera vela toma liquidez
    primera_toma = (
        vela_anterior["low"]
        < asia_low
    )

    # Primera vela termina debajo
    primera_cierre = (
        vela_anterior["close"]
        < asia_low
    )

    # Segunda vela recupera el movimiento
    segunda_confirma = (
        vela_actual["close"]
        > vela_anterior["high"]
    )

    return (
        primera_toma
        and
        primera_cierre
        and
        segunda_confirma
    )


# ============================================================
# 8. MODELO 2 - VENTA
# ============================================================

def modelo_2_venta(
    vela_anterior,
    vela_actual,
    asia_high
):

    primera_toma = (
        vela_anterior["high"]
        > asia_high
    )

    primera_cierre = (
        vela_anterior["close"]
        > asia_high
    )

    segunda_confirma = (
        vela_actual["close"]
        < vela_anterior["low"]
    )

    return (
        primera_toma
        and
        primera_cierre
        and
        segunda_confirma
    )


# ============================================================
# 9. GENERAR SEÑAL
# ============================================================

def buscar_senal(
    m5,
    h1
):

    df = m5.copy()

    # --------------------------------------------------------
    # Fecha y hora
    # --------------------------------------------------------

    df["fecha"] = df["time"].dt.date

    df["hora"] = df["time"].dt.hour

    # --------------------------------------------------------
    # Rango Asia
    # --------------------------------------------------------

    rango = calcular_asia(df)

    df = df.merge(
        rango,
        on="fecha",
        how="left"
    )

    # --------------------------------------------------------
    # Tendencia H1
    # --------------------------------------------------------

    tendencia = preparar_h1(h1)

    tendencia = tendencia[
        [
            "time",
            "tendencia"
        ]
    ]

    df = pd.merge_asof(
        df.sort_values("time"),
        tendencia.sort_values("time"),
        on="time",
        direction="backward"
    )

    senales = []

    # ========================================================
    # RECORRER VELAS
    # ========================================================

    for i in range(
        1,
        len(df)
    ):

        vela = df.iloc[i]

        anterior = df.iloc[i - 1]

        # ----------------------------------------------------
        # Solo durante Londres / NY
        # ----------------------------------------------------

        if not (
            SESION_INICIO
            <= vela["hora"]
            <= SESION_FIN
        ):
            continue

        # ----------------------------------------------------
        # Verificar Asia
        # ----------------------------------------------------

        if pd.isna(
            vela["asia_high"]
        ):

            continue

        if pd.isna(
            vela["asia_low"]
        ):

            continue

        # ====================================================
        # COMPRA
        # ====================================================

        if vela["tendencia"] == 1:

            confirmacion = False

            modelo = ""

            # ------------------------------------------------
            # MODELO 1
            # ------------------------------------------------

            if modelo_1_compra(
                vela,
                vela["asia_low"]
            ):

                confirmacion = True

                modelo = "MODELO_1"

            # ------------------------------------------------
            # MODELO 2
            # ------------------------------------------------

            elif modelo_2_compra(
                anterior,
                vela,
                vela["asia_low"]
            ):

                confirmacion = True

                modelo = "MODELO_2"

            # ------------------------------------------------
            # CREAR SEÑAL
            # ------------------------------------------------

            if confirmacion:

                entry = vela["close"]

                # SL debajo de la toma de liquidez
                sl = min(
                    vela["low"],
                    vela["asia_low"]
                )

                riesgo = (
                    entry - sl
                )

                if riesgo <= 0:

                    continue

                tp = (
                    entry
                    +
                    riesgo * RR
                )

                senales.append({

                    "time":
                        vela["time"],

                    "tipo":
                        "BUY",

                    "modelo":
                        modelo,

                    "entry":
                        entry,

                    "sl":
                        sl,

                    "tp":
                        tp,

                    "asia_high":
                        vela["asia_high"],

                    "asia_low":
                        vela["asia_low"],

                    "tendencia":
                        "ALCISTA"

                })

        # ====================================================
        # VENTA
        # ====================================================

        elif vela["tendencia"] == -1:

            confirmacion = False

            modelo = ""

            # ------------------------------------------------
            # MODELO 1
            # ------------------------------------------------

            if modelo_1_venta(
                vela,
                vela["asia_high"]
            ):

                confirmacion = True

                modelo = "MODELO_1"

            # ------------------------------------------------
            # MODELO 2
            # ------------------------------------------------

            elif modelo_2_venta(
                anterior,
                vela,
                vela["asia_high"]
            ):

                confirmacion = True

                modelo = "MODELO_2"

            # ------------------------------------------------
            # CREAR SEÑAL
            # ------------------------------------------------

            if confirmacion:

                entry = vela["close"]

                # SL encima de la liquidez
                sl = max(
                    vela["high"],
                    vela["asia_high"]
                )

                riesgo = (
                    sl - entry
                )

                if riesgo <= 0:

                    continue

                tp = (
                    entry
                    -
                    riesgo * RR
                )

                senales.append({

                    "time":
                        vela["time"],

                    "tipo":
                        "SELL",

                    "modelo":
                        modelo,

                    "entry":
                        entry,

                    "sl":
                        sl,

                    "tp":
                        tp,

                    "asia_high":
                        vela["asia_high"],

                    "asia_low":
                        vela["asia_low"],

                    "tendencia":
                        "BAJISTA"

                })

    # ========================================================
    # CONVERTIR A DATAFRAME
    # ========================================================

    if len(senales) == 0:

        return pd.DataFrame()

    return pd.DataFrame(
        senales
    )