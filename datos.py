# ============================================================
# CONEXIÓN Y DATOS MT5
# EURUSDm
# ============================================================

import MetaTrader5 as mt5
import pandas as pd

from datetime import datetime, timedelta

from config import (
    LOGIN,
    PASSWORD,
    SERVER,
    SYMBOL,
    DIAS_HISTORICOS
)


# ============================================================
# CONECTAR A MT5
# ============================================================

def conectar_mt5():

    print("\n")
    print("=" * 60)
    print("       CONECTANDO CON METATRADER 5")
    print("=" * 60)

    print("Cuenta :", LOGIN)
    print("Servidor:", SERVER)
    print("Símbolo :", SYMBOL)

    # --------------------------------------------------------
    # Conexión
    # --------------------------------------------------------

    conectado = mt5.initialize(
        login=LOGIN,
        password=PASSWORD,
        server=SERVER,
        timeout=60000
    )

    if not conectado:

        print("\n❌ ERROR DE CONEXIÓN")

        print(
            "Código:",
            mt5.last_error()
        )

        mt5.shutdown()

        return False

    # --------------------------------------------------------
    # Información de cuenta
    # --------------------------------------------------------

    cuenta = mt5.account_info()

    if cuenta is None:

        print(
            "\n❌ No se pudo obtener "
            "información de la cuenta."
        )

        print(
            "Error:",
            mt5.last_error()
        )

        mt5.shutdown()

        return False

    print("\n✅ CUENTA CONECTADA")

    print(
        "Login:",
        cuenta.login
    )

    print(
        "Servidor:",
        cuenta.server
    )

    print(
        "Balance:",
        cuenta.balance
    )

    print(
        "Equity:",
        cuenta.equity
    )

    # --------------------------------------------------------
    # Verificar símbolo
    # --------------------------------------------------------

    simbolo = mt5.symbol_info(
        SYMBOL
    )

    if simbolo is None:

        print(
            "\n❌ No se encontró:",
            SYMBOL
        )

        print(
            "\nBuscando símbolos EURUSD..."
        )

        simbolos = mt5.symbols_get()

        if simbolos is not None:

            encontrados = []

            for s in simbolos:

                if "EURUSD" in s.name.upper():

                    encontrados.append(
                        s.name
                    )

            for nombre in encontrados:

                print(
                    "   ",
                    nombre
                )

        mt5.shutdown()

        return False

    # --------------------------------------------------------
    # Activar símbolo
    # --------------------------------------------------------

    if not simbolo.visible:

        print(
            "\nActivando",
            SYMBOL,
            "..."
        )

        if not mt5.symbol_select(
            SYMBOL,
            True
        ):

            print(
                "❌ No se pudo activar",
                SYMBOL
            )

            mt5.shutdown()

            return False

    print(
        "\n✅ Símbolo disponible:",
        SYMBOL
    )

    return True


# ============================================================
# DESCARGAR TEMPORALIDAD
# ============================================================

def descargar_temporalidad(
    timeframe,
    nombre,
    fecha_inicio,
    fecha_fin
):

    print(
        f"\nDescargando {nombre}..."
    )

    rates = mt5.copy_rates_range(
        SYMBOL,
        timeframe,
        fecha_inicio,
        fecha_fin
    )

    if rates is None:

        print(
            f"❌ Error en {nombre}:",
            mt5.last_error()
        )

        return None

    if len(rates) == 0:

        print(
            f"❌ No hay datos para {nombre}"
        )

        return None

    df = pd.DataFrame(
        rates
    )

    # --------------------------------------------------------
    # Fecha
    # --------------------------------------------------------

    df["time"] = pd.to_datetime(
        df["time"],
        unit="s"
    )

    # --------------------------------------------------------
    # Ordenar
    # --------------------------------------------------------

    df = df.sort_values(
        "time"
    )

    df = df.reset_index(
        drop=True
    )

    print(
        f"✅ {nombre}:",
        len(df),
        "velas"
    )

    return df


# ============================================================
# DESCARGAR TODOS LOS DATOS
# ============================================================

def descargar_datos():

    fecha_fin = datetime.now()

    fecha_inicio = (
        fecha_fin
        -
        timedelta(
            days=DIAS_HISTORICOS
        )
    )

    print("\n")
    print("=" * 60)
    print("       DESCARGANDO DATOS HISTÓRICOS")
    print("=" * 60)

    print(
        "Símbolo:",
        SYMBOL
    )

    print(
        "Días:",
        DIAS_HISTORICOS
    )

    # ========================================================
    # H1
    # ========================================================

    h1 = descargar_temporalidad(

        mt5.TIMEFRAME_H1,

        "H1",

        fecha_inicio,

        fecha_fin

    )

    if h1 is None:

        return None

    # ========================================================
    # M15
    # ========================================================

    m15 = descargar_temporalidad(

        mt5.TIMEFRAME_M15,

        "M15",

        fecha_inicio,

        fecha_fin

    )

    if m15 is None:

        return None

    # ========================================================
    # M5
    # ========================================================

    m5 = descargar_temporalidad(

        mt5.TIMEFRAME_M5,

        "M5",

        fecha_inicio,

        fecha_fin

    )

    if m5 is None:

        return None

    # ========================================================
    # IMPORTANTE
    #
    # NO DESCARGAMOS M1 TODAVÍA.
    #
    # Tu captura mostró:
    #
    # ERROR M1 (-2, Invalid params)
    #
    # Y nuestra primera estrategia no necesita M1.
    # ========================================================

    datos = {

        "H1": h1,

        "M15": m15,

        "M5": m5

    }

    print("\n")
    print("=" * 60)
    print("       DATOS DESCARGADOS CORRECTAMENTE")
    print("=" * 60)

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

    print("=" * 60)

    return datos